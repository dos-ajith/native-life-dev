from collections.abc import Sequence

from fastapi import UploadFile

from app.core.deal_error_codes import DealErrorCode, deal_error
from app.core.exceptions import BusinessRuleError
from app.core.messages import DealMessages
from app.core.storage import delete_private_document, save_deal_image
from app.models.deal import Deal
from app.models.deal_image import DealImage


def ensure_single_cover(files: Sequence[UploadFile]) -> None:
    if len(files) > 1:
        raise BusinessRuleError(
            DealMessages.COVER_LIMIT, errors=deal_error(DealErrorCode.COVER_LIMIT)
        )


def store_deal_cover(file: UploadFile, private_upload_dir: str) -> DealImage:
    return _store(file, private_upload_dir, is_item_photo=False)


def store_item_photo(file: UploadFile, private_upload_dir: str) -> DealImage:
    return _store(file, private_upload_dir, is_item_photo=True)


def detach_unused_item_photos(deal: Deal) -> list[str]:
    used_ids = {item.image_id for item in deal.items}
    unused = [photo for photo in deal.item_photos if photo.id not in used_ids]
    for photo in unused:
        deal.item_photos.remove(photo)
    return [photo.storage_path for photo in unused]


def delete_image_files(storage_paths: Sequence[str]) -> None:
    for storage_path in storage_paths:
        delete_private_document(storage_path)


def _store(file: UploadFile, private_upload_dir: str, *, is_item_photo: bool) -> DealImage:
    storage_path, content_type, size_bytes = save_deal_image(file, private_upload_dir)
    return DealImage(
        storage_path=storage_path,
        content_type=content_type,
        file_size_bytes=size_bytes,
        is_thumbnail=not is_item_photo,
        is_item_photo=is_item_photo,
        sort_order=0,
    )
