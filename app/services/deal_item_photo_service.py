from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import NotFoundError
from app.core.messages import DealMessages
from app.core.storage import delete_private_document
from app.models.user import User
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_image_storage import (
    delete_image_files,
    detach_unused_item_photos,
    store_item_photo,
)
from app.services.deal_item_service import find_deal_item
from app.services.deal_service import DealService

ENTITY_TYPE = "deal_item"


class DealItemPhotoService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._deal_service = DealService(db)
        self._activity_logs = ActivityLogService(db)

    def set(
        self,
        deal_id: UUID,
        item_id: UUID,
        file: UploadFile,
        private_upload_dir: str,
        actor: User,
    ) -> DealRead:
        deal = self._deal_service.get_owned_draft(deal_id, actor)
        item = find_deal_item(deal, item_id)
        photo = store_item_photo(file, private_upload_dir)
        storage_path = photo.storage_path
        try:
            deal.item_photos.append(photo)
            self._db.flush()
            item.image_id = photo.id
            replaced_files = detach_unused_item_photos(deal)
            saved = self._deals.save(deal)
        except Exception:
            self._db.rollback()
            delete_private_document(storage_path)
            raise
        delete_image_files(replaced_files)
        self._log(actor, ActivityAction.DEAL_ITEM_PHOTO_SET, item_id, deal_id)
        return DealRead.from_deal(saved, actor)

    def remove(self, deal_id: UUID, item_id: UUID, actor: User) -> DealRead:
        deal = self._deal_service.get_owned_draft(deal_id, actor)
        item = find_deal_item(deal, item_id)
        if item.image_id is None:
            raise NotFoundError(DealMessages.ITEM_PHOTO_NOT_FOUND)
        item.image_id = None
        removed_files = detach_unused_item_photos(deal)
        saved = self._deals.save(deal)
        delete_image_files(removed_files)
        self._log(actor, ActivityAction.DEAL_ITEM_PHOTO_REMOVED, item_id, deal_id)
        return DealRead.from_deal(saved, actor)

    def _log(self, actor: User, action: str, item_id: UUID, deal_id: UUID) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=item_id,
            metadata={"deal_id": str(deal_id)},
        )
