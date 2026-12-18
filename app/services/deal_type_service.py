from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import DealMessages
from app.models.category import Category, CategoryStatus
from app.models.deal import (
    BULK_DEAL_CATEGORY_SLUG,
    DEAL_TYPE_CATEGORY_NAMES,
    DEALS_ROOT_CATEGORY_NAME,
    DealType,
)
from app.repositories.category_repository import CategoryRepository
from app.services.category_service import CategoryService


def _is_bulk(category: Category) -> bool:
    bulk_name = DEAL_TYPE_CATEGORY_NAMES[DealType.BULK_DEAL]
    return (
        category.slug == BULK_DEAL_CATEGORY_SLUG or category.name.casefold() == bulk_name.casefold()
    )


class DealTypeService:
    def __init__(self, db: Session) -> None:
        self._categories = CategoryRepository(db)
        self._category_rules = CategoryService(db)

    def resolve(
        self, deal_type: DealType | None, category_id: UUID | None
    ) -> tuple[DealType, UUID]:
        if deal_type is not None:
            return deal_type, self._category_id_for(deal_type)
        if category_id is None:
            raise BusinessRuleError(DealMessages.TYPE_REQUIRED)
        return self._type_for(category_id), category_id

    def _type_for(self, category_id: UUID) -> DealType:
        self._category_rules.ensure_assignable_under(category_id, DEALS_ROOT_CATEGORY_NAME)
        chain = self._categories.get_chain(category_id)
        return DealType.BULK_DEAL if any(map(_is_bulk, chain)) else DealType.DEAL

    def _category_id_for(self, deal_type: DealType) -> UUID:
        root = self._categories.find_by_name(None, DEALS_ROOT_CATEGORY_NAME)
        if root is None:
            raise BusinessRuleError(DealMessages.CATEGORIES_NOT_SET_UP)
        category = self._categories.find_by_name(root.id, DEAL_TYPE_CATEGORY_NAMES[deal_type])
        if (
            category is None
            or category.status != CategoryStatus.PUBLISHED
            or not category.is_active
        ):
            return root.id
        return category.id
