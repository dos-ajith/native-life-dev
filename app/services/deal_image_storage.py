from collections.abc import Sequence

from fastapi import UploadFile

from app.core.exceptions import BusinessRuleError
from app.core.messages import DealMessages
from app.core.storage import delete_private_document, save_deal_image
from app.models.deal import Deal
from app.models.deal_image import DealImage
from app.schemas.deal import MAX_DEAL_IMAGES, NewDealItem


def store_deal_images(files: Sequence[UploadFile], private_upload_dir: str) -> list[DealImage]:
    if len(files) > MAX_DEAL_IMAGES:
        raise BusinessRuleError(DealMessages.TOO_MANY_IMAGES.format(limit=MAX_DEAL_IMAGES))
    images: list[DealImage] = []
    try:
        for position, file in enumerate(files):
            storage_path, content_type, size_bytes = save_deal_image(file, private_upload_dir)
            images.append(
                DealImage(
                    storage_path=storage_path,
                    content_type=content_type,
                    file_size_bytes=size_bytes,
                    is_thumbnail=position == 0,
                    sort_order=position,
                )
            )
    except Exception:
        discard_deal_images(images)
        raise
    return images


def store_item_photo(file: UploadFile, private_upload_dir: str) -> DealImage:
    storage_path, content_type, size_bytes = save_deal_image(file, private_upload_dir)
    return DealImage(
        storage_path=storage_path,
        content_type=content_type,
        file_size_bytes=size_bytes,
        is_item_photo=True,
    )


def store_item_photos(files: Sequence[UploadFile], private_upload_dir: str) -> list[DealImage]:
    photos: list[DealImage] = []
    try:
        for file in files:
            photos.append(store_item_photo(file, private_upload_dir))
    except Exception:
        discard_deal_images(photos)
        raise
    return photos


def ensure_item_images_match(items: Sequence[NewDealItem], files: Sequence[UploadFile]) -> None:
    used = {item.image_index for item in items if item.image_index is not None}
    if used != set(range(len(files))):
        raise BusinessRuleError(DealMessages.ITEM_IMAGES_MISMATCH)


def detach_unused_item_photos(deal: Deal) -> list[str]:
    used_ids = {item.image_id for item in deal.items}
    unused = [photo for photo in deal.item_photos if photo.id not in used_ids]
    for photo in unused:
        deal.item_photos.remove(photo)
    return [photo.storage_path for photo in unused]


def delete_image_files(storage_paths: Sequence[str]) -> None:
    for storage_path in storage_paths:
        delete_private_document(storage_path)


def discard_deal_images(images: Sequence[DealImage]) -> None:
    for image in images:
        delete_private_document(image.storage_path)
