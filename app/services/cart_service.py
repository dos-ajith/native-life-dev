from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import CartMessages, DealMessages
from app.core.payments import PaymentGateway
from app.models.cart_item import CartItem
from app.models.deal import Deal
from app.models.deal_item import DealItem
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.cart_repository import CartRepository
from app.repositories.deal_participant_repository import DealParticipantRepository
from app.repositories.deal_repository import DealRepository
from app.schemas.cart import (
    CartCheckout,
    CartDealAdd,
    CartDealGroupRead,
    CartDealUpdate,
    CartItemAdd,
    CartItemUpdate,
    CartProductAdd,
    CartRead,
    cart_deal_sets,
)
from app.schemas.deal import MAX_ORDER_LINE_QUANTITY
from app.schemas.deal_order import DealOrderCreate, DealOrderLineCreate, OrderDetails
from app.schemas.order import OrderRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal
from app.services.deal_availability import ensure_deal_open
from app.services.deal_order_service import DealOrderService
from app.services.deal_sets import (
    ensure_reaches_minimum,
    ensure_sets_allowed,
    ensure_sold_as_set,
    ensure_sold_by_item,
    set_out_of_stock_error,
)
from app.services.product_cart_service import ProductCartService

ENTITY_TYPE = "cart_item"
DEAL_ENTITY_TYPE = "deal"


class CartService:
    def __init__(
        self,
        db: Session,
        registry: PluginRegistry | None = None,
        gateway: PaymentGateway | None = None,
    ) -> None:
        self._db = db
        self._carts = CartRepository(db)
        self._deals = DealRepository(db)
        self._participants = DealParticipantRepository(db)
        self._orders = DealOrderService(db, registry, gateway)
        self._products = ProductCartService(db, registry, gateway)
        self._activity_logs = ActivityLogService(db)

    def get(self, actor: User) -> CartRead:
        lines = self._carts.list_for_user(actor.id)
        deals = self._deals.get_by_ids(list({line.deal_item.deal_id for line in lines}))
        groups: dict[UUID, list[CartItem]] = {}
        for line in lines:
            groups.setdefault(line.deal_item.deal_id, []).append(line)
        businesses, product_quantity = self._products.groups(actor)
        return CartRead(
            deals=[
                CartDealGroupRead.from_lines(deals[deal_id], group)
                for deal_id, group in groups.items()
                if deal_id in deals
            ],
            businesses=businesses,
            total_quantity=sum(line.quantity for line in lines) + product_quantity,
        )

    def add_product(self, payload: CartProductAdd, actor: User) -> CartRead:
        self._products.add(payload, actor)
        return self.get(actor)

    def update_product(self, cart_item_id: UUID, payload: CartItemUpdate, actor: User) -> CartRead:
        self._products.update(cart_item_id, payload, actor)
        return self.get(actor)

    def remove_product(self, cart_item_id: UUID, actor: User) -> CartRead:
        self._products.remove(cart_item_id, actor)
        return self.get(actor)

    def remove_business(self, business_id: UUID, actor: User) -> CartRead:
        self._products.remove_business(business_id, actor)
        return self.get(actor)

    def checkout_business(self, business_id: UUID, details: OrderDetails, actor: User) -> OrderRead:
        return self._products.checkout_business(business_id, details, actor)

    def checkout_all_businesses(self, details: OrderDetails, actor: User) -> list[OrderRead]:
        return self._products.checkout_all(details, actor)

    def add_item(self, payload: CartItemAdd, actor: User) -> CartRead:
        item = self._carts.get_deal_item(payload.deal_item_id)
        if item is None:
            raise NotFoundError(DealMessages.ITEM_NOT_FOUND)
        deal = get_deal(self._deals, item.deal_id)
        self._ensure_joined(deal, actor)
        ensure_deal_open(deal)
        ensure_sold_by_item(deal)
        if item.deal_price is None or (deal.business_id is not None and item.product_id is None):
            raise BusinessRuleError(DealMessages.ORDER_ITEM_NOT_ORDERABLE.format(name=item.name))
        existing = self._carts.find(actor.id, item.id)
        quantity = payload.quantity + (existing.quantity if existing else 0)
        _ensure_quantity_allowed(quantity)
        ensure_reaches_minimum(item, quantity)
        _ensure_quantity_available(item, quantity)
        if existing is None:
            line = self._carts.add(
                CartItem(user_id=actor.id, deal_item_id=item.id, quantity=quantity)
            )
            action = ActivityAction.CART_ITEM_ADDED
        else:
            existing.quantity = quantity
            line = existing
            action = ActivityAction.CART_ITEM_UPDATED
        self._commit()
        self._log(actor, action, line)
        return self.get(actor)

    def update_item(self, cart_item_id: UUID, payload: CartItemUpdate, actor: User) -> CartRead:
        line = self._owned(cart_item_id, actor)
        ensure_sold_by_item(get_deal(self._deals, line.deal_item.deal_id))
        ensure_reaches_minimum(line.deal_item, payload.quantity)
        _ensure_quantity_available(line.deal_item, payload.quantity)
        line.quantity = payload.quantity
        self._commit()
        self._log(actor, ActivityAction.CART_ITEM_UPDATED, line)
        return self.get(actor)

    def remove_item(self, cart_item_id: UUID, actor: User) -> CartRead:
        line = self._owned(cart_item_id, actor)
        self._ensure_removable(line)
        metadata = _log_metadata(line)
        self._carts.delete(line)
        self._commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.CART_ITEM_REMOVED,
            entity_type=ENTITY_TYPE,
            entity_id=cart_item_id,
            metadata=metadata,
        )
        return self.get(actor)

    def add_deal(self, payload: CartDealAdd, actor: User) -> CartRead:
        deal = get_deal(self._deals, payload.deal_id)
        lines = self._deal_lines(deal.id, actor)
        action = ActivityAction.CART_DEAL_UPDATED if lines else ActivityAction.CART_DEAL_ADDED
        self._store_sets(deal, lines, payload.sets, actor)
        self._log_sets(actor, action, deal.id, payload.sets)
        return self.get(actor)

    def update_deal(self, deal_id: UUID, payload: CartDealUpdate, actor: User) -> CartRead:
        lines = self._deal_lines(deal_id, actor)
        if not lines:
            raise NotFoundError(CartMessages.DEAL_NOT_IN_CART)
        self._store_sets(get_deal(self._deals, deal_id), lines, payload.sets, actor)
        self._log_sets(actor, ActivityAction.CART_DEAL_UPDATED, deal_id, payload.sets)
        return self.get(actor)

    def remove_deal(self, deal_id: UUID, actor: User) -> CartRead:
        removed = self._carts.remove_for_deal(actor.id, deal_id)
        if removed == 0:
            raise NotFoundError(CartMessages.DEAL_NOT_IN_CART)
        self._commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.CART_DEAL_REMOVED,
            entity_type=DEAL_ENTITY_TYPE,
            entity_id=deal_id,
            metadata={"removed_lines": removed},
        )
        return self.get(actor)

    def checkout(self, payload: CartCheckout, actor: User) -> OrderRead:
        lines = self._deal_lines(payload.deal_id, actor)
        if not lines:
            raise BusinessRuleError(CartMessages.NOTHING_TO_CHECK_OUT)
        sets = cart_deal_sets(get_deal(self._deals, payload.deal_id), lines)
        items = [
            DealOrderLineCreate(deal_item_id=line.deal_item_id, quantity=line.quantity)
            for line in lines
        ]
        order = DealOrderCreate(
            **payload.model_dump(exclude={"deal_id"}),
            items=items if sets is None else None,
            sets=sets,
        )
        return self._orders.place(payload.deal_id, order, actor)

    def _deal_lines(self, deal_id: UUID, actor: User) -> list[CartItem]:
        return [
            line
            for line in self._carts.list_for_user(actor.id)
            if line.deal_item.deal_id == deal_id
        ]

    def _store_sets(self, deal: Deal, lines: list[CartItem], sets: int, actor: User) -> None:
        self._ensure_joined(deal, actor)
        ensure_deal_open(deal)
        ensure_sold_as_set(deal)
        ensure_sets_allowed(deal, sets)
        for item in deal.items:
            needed = item.min_quantity * sets
            remaining = _remaining_quantity(item)
            if remaining is not None and needed > remaining:
                raise set_out_of_stock_error(item, needed, remaining)
        existing = {line.deal_item_id: line for line in lines}
        try:
            for item in deal.items:
                quantity = item.min_quantity * sets
                if item.id in existing:
                    existing[item.id].quantity = quantity
                else:
                    self._carts.add(
                        CartItem(user_id=actor.id, deal_item_id=item.id, quantity=quantity)
                    )
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(CartMessages.CONFLICT) from exc

    def _ensure_removable(self, line: CartItem) -> None:
        deal = self._deals.get_by_ids([line.deal_item.deal_id])[line.deal_item.deal_id]
        ensure_sold_by_item(deal)

    def _log_sets(self, actor: User, action: str, deal_id: UUID, sets: int) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=DEAL_ENTITY_TYPE,
            entity_id=deal_id,
            metadata={"sets": sets},
        )

    def _ensure_joined(self, deal: Deal, actor: User) -> None:
        if not self._participants.exists(deal.id, actor.id):
            raise BusinessRuleError(DealMessages.JOIN_REQUIRED)

    def _owned(self, cart_item_id: UUID, actor: User) -> CartItem:
        line = self._carts.get_owned(cart_item_id, actor.id)
        if line is None:
            raise NotFoundError(CartMessages.ITEM_NOT_FOUND)
        return line

    def _commit(self) -> None:
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(CartMessages.CONFLICT) from exc

    def _log(self, actor: User, action: str, line: CartItem) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=line.id,
            metadata=_log_metadata(line),
        )


def _log_metadata(line: CartItem) -> dict[str, str | int]:
    return {"deal_item_id": str(line.deal_item_id), "quantity": line.quantity}


def _ensure_quantity_allowed(quantity: int) -> None:
    if quantity > MAX_ORDER_LINE_QUANTITY:
        raise BusinessRuleError(
            CartMessages.QUANTITY_TOO_HIGH.format(limit=MAX_ORDER_LINE_QUANTITY)
        )


def _remaining_quantity(item: DealItem) -> int | None:
    if item.quantity is None:
        return None
    return max(item.quantity - item.ordered_quantity, 0)


def _ensure_quantity_available(item: DealItem, quantity: int) -> None:
    remaining = _remaining_quantity(item)
    if remaining is not None and quantity > remaining:
        raise BusinessRuleError(
            DealMessages.ORDER_ITEM_LIMIT_EXCEEDED.format(remaining=remaining, name=item.name)
        )
