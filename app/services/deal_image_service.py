from collections.abc import Iterable
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import NotFoundError
from app.core.messages import DealMessages
from app.core.storage import delete_private_document
from app.models.deal import Deal
from app.models.deal_image import DealImage
from app.models.user import User
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import DealAccessPolicy, get_deal
from app.services.deal_expiry_service import DealExpiryService
from app.services.deal_image_storage import delete_image_files, store_deal_cover
from app.services.deal_service import DealService

ENTITY_TYPE = "deal_image"


def _find_image(images: Iterable[DealImage], image_id: UUID) -> DealImage:
    image = next((image for image in images if image.id == image_id), None)
    if image is None:
        raise NotFoundError(DealMessages.IMAGE_NOT_FOUND)
    return image


def _retire_cover(deal: Deal, cover: DealImage) -> list[str]:
    if any(item.image_id == cover.id for item in deal.items):
        cover.is_thumbnail = False
        cover.is_item_photo = True
        return []
    deal.images.remove(cover)
    return [cover.storage_path]


class DealImageService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._deal_service = DealService(db)
        self._access = DealAccessPolicy(db)
        self._expiry = DealExpiryService(db)
        self._activity_logs = ActivityLogService(db)

    def set_cover(
        self, deal_id: UUID, file: UploadFile, private_upload_dir: str, actor: User
    ) -> DealRead:
        deal = self._deal_service.get_owned_draft(deal_id, actor)
        cover = store_deal_cover(file, private_upload_dir)
        storage_path = cover.storage_path
        current = next((image for image in deal.images if image.is_thumbnail), None)
        replaced_files: list[str] = []
        try:
            if current is not None:
                cover.sort_order = current.sort_order
                replaced_files = _retire_cover(deal, current)
                self._db.flush()
            deal.images.append(cover)
            saved = self._deals.save(deal)
        except Exception:
            self._db.rollback()
            delete_private_document(storage_path)
            raise
        delete_image_files(replaced_files)
        self._log(actor, ActivityAction.DEAL_IMAGE_ADDED, cover.id, deal.id)
        return DealRead.from_deal(saved, actor)

    def remove(self, deal_id: UUID, image_id: UUID, actor: User) -> DealRead:
        deal = self._deal_service.get_owned_draft(deal_id, actor)
        image = _find_image(deal.images, image_id)
        storage_path = image.storage_path
        for item in deal.items:
            if item.image_id == image_id:
                item.image_id = None
        deal.images.remove(image)
        self._db.flush()
        if image.is_thumbnail and deal.images:
            deal.images[0].is_thumbnail = True
        saved = self._deals.save(deal)
        delete_private_document(storage_path)
        self._log(actor, ActivityAction.DEAL_IMAGE_REMOVED, image_id, deal.id)
        return DealRead.from_deal(saved, actor)

    def set_thumbnail(self, deal_id: UUID, image_id: UUID, actor: User) -> DealRead:
        deal = self._deal_service.get_owned_draft(deal_id, actor)
        image = _find_image(deal.images, image_id)
        for other in deal.images:
            if other.is_thumbnail and other.id != image_id:
                other.is_thumbnail = False
        self._db.flush()
        image.is_thumbnail = True
        saved = self._deals.save(deal)
        self._log(actor, ActivityAction.DEAL_THUMBNAIL_SET, image_id, deal.id)
        return DealRead.from_deal(saved, actor)

    def get_viewable(self, deal_id: UUID, image_id: UUID, viewer: User) -> DealImage:
        self._expiry.expire_overdue()
        deal = get_deal(self._deals, deal_id)
        self._access.ensure_can_view(deal, viewer)
        return _find_image([*deal.images, *deal.item_photos], image_id)

    def _log(self, actor: User, action: str, image_id: UUID, deal_id: UUID) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=image_id,
            metadata={"deal_id": str(deal_id)},
        )
