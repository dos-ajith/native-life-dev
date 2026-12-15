from app.core.deal_error_codes import DealErrorCode, deal_error
from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.messages import DealMessages
from app.models.deal import Deal, DealPurchaseMode
from app.models.deal_item import DealItem
from app.schemas.deal import MAX_ORDER_LINE_QUANTITY, MIN_SET_ITEMS


def is_sold_as_set(deal: Deal) -> bool:
    return deal.purchase_mode == DealPurchaseMode.ALL_TOGETHER


def sold_as_set_error() -> BusinessRuleError:
    return BusinessRuleError(
        DealMessages.SOLD_AS_SET, errors=deal_error(DealErrorCode.ALL_TOGETHER)
    )


def ensure_sold_by_item(deal: Deal) -> None:
    if is_sold_as_set(deal):
        raise sold_as_set_error()


def ensure_sold_as_set(deal: Deal) -> None:
    if not is_sold_as_set(deal):
        raise BusinessRuleError(DealMessages.SOLD_BY_ITEM)


def ensure_enough_items_for_set(mode: DealPurchaseMode, item_count: int) -> None:
    if mode == DealPurchaseMode.ALL_TOGETHER and item_count < MIN_SET_ITEMS:
        raise BusinessRuleError(
            DealMessages.SET_NEEDS_ITEMS.format(minimum=MIN_SET_ITEMS),
            errors=deal_error(DealErrorCode.BUNDLE_NEEDS_ITEMS),
        )


def ensure_set_is_priced(deal: Deal) -> None:
    if not is_sold_as_set(deal):
        return
    for item in deal.items:
        if item.deal_price is None:
            raise BusinessRuleError(DealMessages.SET_NEEDS_PRICES.format(name=item.name))


def ensure_min_within_quantity(name: str, min_quantity: int, quantity: int | None) -> None:
    if quantity is not None and min_quantity > quantity:
        raise BusinessRuleError(
            DealMessages.MIN_ABOVE_QUANTITY.format(name=name, quantity=quantity),
            errors=deal_error(DealErrorCode.ITEM_MIN_ABOVE_QUANTITY),
        )


def ensure_reaches_minimum(item: DealItem, quantity: int) -> None:
    if quantity < item.min_quantity:
        raise BusinessRuleError(
            DealMessages.ITEM_BELOW_MIN.format(
                minimum=_with_unit(item, item.min_quantity), name=item.name
            ),
            errors=deal_error(DealErrorCode.ITEM_BELOW_MIN),
        )


def ensure_sets_allowed(deal: Deal, sets: int) -> None:
    limit = MAX_ORDER_LINE_QUANTITY // max(item.min_quantity for item in deal.items)
    if sets > limit:
        raise BusinessRuleError(DealMessages.TOO_MANY_SETS.format(limit=limit))


def set_out_of_stock_error(item: DealItem, needed: int, remaining: int) -> ConflictError:
    return ConflictError(
        DealMessages.SET_OUT_OF_STOCK.format(
            name=item.name,
            needed=_with_unit(item, needed),
            remaining=_with_unit(item, remaining),
        ),
        errors=deal_error(DealErrorCode.OUT_OF_STOCK),
    )


def _with_unit(item: DealItem, quantity: int) -> str:
    return f"{quantity} {item.unit}" if item.unit else str(quantity)
