import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.exceptions import BusinessRuleError
from app.core.messages import StorageMessages

MEDIA_URL_PREFIX = "/media"
WEBP_MEDIA_TYPE = "image/webp"
WEBP_EXTENSION = ".webp"

MAX_PROFILE_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_PROFILE_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

MAX_POST_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_POST_IMAGE_TYPES = ALLOWED_PROFILE_IMAGE_TYPES

MAX_POST_VIDEO_BYTES = 100 * 1024 * 1024
ALLOWED_POST_VIDEO_TYPES = {
    "video/mp4": ".mp4",
    "video/quicktime": ".mov",
    "video/webm": ".webm",
}

ROLE_UPGRADE_DOCUMENTS_SUBDIR = "role_upgrade_documents"
BUSINESS_DOCUMENTS_SUBDIR = "business_documents"
AADHAAR_DOCUMENTS_SUBDIR = "aadhaar_documents"
DEAL_IMAGES_SUBDIR = "deal_images"
DELIVERY_PROOFS_SUBDIR = "delivery_proofs"
VEHICLE_DOCUMENTS_SUBDIR = "vehicle_documents"
SELLER_DOCUMENTS_SUBDIR = "seller_documents"
FARM_FILES_SUBDIR = "farm_files"
MAX_DELIVERY_PROOF_BYTES = 10 * 1024 * 1024
ALLOWED_DELIVERY_PROOF_TYPES = ALLOWED_PROFILE_IMAGE_TYPES
CONTENT_TYPE_ALIASES = {"image/jpg": "image/jpeg", "image/pjpeg": "image/jpeg"}
GENERIC_CONTENT_TYPES = frozenset({"", "application/octet-stream", "binary/octet-stream"})
FILE_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"%PDF-", "application/pdf"),
)
WEBP_RIFF_MARKER = b"RIFF"
WEBP_FORMAT_MARKER = b"WEBP"
SIGNATURE_PROBE_BYTES = 16
DIRECT_MESSAGE_MEDIA_SUBDIR = "direct_message_media"
MAX_PRIVATE_DOCUMENT_BYTES = 10 * 1024 * 1024
ALLOWED_PRIVATE_DOCUMENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def _validate_upload(
    file: UploadFile,
    allowed_types: dict[str, str],
    max_bytes: int,
    invalid_type_message: str,
    too_large_message: str,
) -> str:
    extension = allowed_types.get(file.content_type or "")
    if extension is None:
        raise BusinessRuleError(invalid_type_message)
    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    file.file.seek(0)
    if size > max_bytes:
        raise BusinessRuleError(too_large_message)
    return extension


def _save_upload(
    file: UploadFile,
    upload_dir: str,
    allowed_types: dict[str, str],
    max_bytes: int,
    invalid_type_message: str,
    too_large_message: str,
) -> str:
    extension = _validate_upload(
        file, allowed_types, max_bytes, invalid_type_message, too_large_message
    )
    contents = file.file.read()

    directory = Path(upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}{extension}"
    (directory / filename).write_bytes(contents)

    return f"{MEDIA_URL_PREFIX}/{filename}"


def save_profile_image(file: UploadFile, upload_dir: str) -> str:
    return _save_upload(
        file,
        upload_dir,
        ALLOWED_PROFILE_IMAGE_TYPES,
        MAX_PROFILE_IMAGE_BYTES,
        StorageMessages.INVALID_IMAGE_TYPE,
        StorageMessages.IMAGE_TOO_LARGE,
    )


def validate_post_image(file: UploadFile) -> None:
    _validate_upload(
        file,
        ALLOWED_POST_IMAGE_TYPES,
        MAX_POST_IMAGE_BYTES,
        StorageMessages.INVALID_IMAGE_TYPE,
        StorageMessages.IMAGE_TOO_LARGE,
    )


def validate_post_video(file: UploadFile) -> None:
    _validate_upload(
        file,
        ALLOWED_POST_VIDEO_TYPES,
        MAX_POST_VIDEO_BYTES,
        StorageMessages.INVALID_VIDEO_TYPE,
        StorageMessages.VIDEO_TOO_LARGE,
    )


def save_post_image(file: UploadFile, upload_dir: str) -> str:
    return _save_upload(
        file,
        upload_dir,
        ALLOWED_POST_IMAGE_TYPES,
        MAX_POST_IMAGE_BYTES,
        StorageMessages.INVALID_IMAGE_TYPE,
        StorageMessages.IMAGE_TOO_LARGE,
    )


def save_business_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_lost_found_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_event_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_popular_place_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_native_place_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_community_image(file: UploadFile, upload_dir: str) -> str:
    return save_post_image(file, upload_dir)


def save_post_video(file: UploadFile, upload_dir: str) -> str:
    return _save_upload(
        file,
        upload_dir,
        ALLOWED_POST_VIDEO_TYPES,
        MAX_POST_VIDEO_BYTES,
        StorageMessages.INVALID_VIDEO_TYPE,
        StorageMessages.VIDEO_TOO_LARGE,
    )


def delete_media_file(url: str, upload_dir: str) -> None:
    if not url.startswith(f"{MEDIA_URL_PREFIX}/"):
        return
    filename = Path(url).name
    Path(upload_dir, filename).unlink(missing_ok=True)


def _save_private_document(
    file: UploadFile, private_upload_dir: str, subdir: str
) -> tuple[str, str, int]:
    return _save_private_upload(
        file,
        private_upload_dir,
        subdir,
        ALLOWED_PRIVATE_DOCUMENT_TYPES,
        MAX_PRIVATE_DOCUMENT_BYTES,
        StorageMessages.INVALID_DOCUMENT_TYPE,
        StorageMessages.DOCUMENT_TOO_LARGE,
    )


def _save_private_upload(
    file: UploadFile,
    private_upload_dir: str,
    subdir: str,
    allowed_types: dict[str, str],
    max_bytes: int,
    invalid_type_message: str,
    too_large_message: str,
) -> tuple[str, str, int]:
    contents = file.file.read()
    content_type = _resolve_content_type(file.content_type, contents)
    extension = allowed_types.get(content_type)
    if extension is None:
        raise BusinessRuleError(invalid_type_message)
    if len(contents) > max_bytes:
        raise BusinessRuleError(too_large_message)
    storage_path = _write_private_file(contents, private_upload_dir, subdir, extension)
    return storage_path, content_type, len(contents)


def _write_private_file(
    contents: bytes, private_upload_dir: str, subdir: str, extension: str
) -> str:
    directory = Path(private_upload_dir, subdir)
    directory.mkdir(parents=True, exist_ok=True)
    storage_path = directory / f"{uuid.uuid4()}{extension}"
    storage_path.write_bytes(contents)
    return str(storage_path)


def _resolve_content_type(declared: str | None, contents: bytes) -> str:
    normalized = (declared or "").split(";")[0].strip().lower()
    normalized = CONTENT_TYPE_ALIASES.get(normalized, normalized)
    if normalized in GENERIC_CONTENT_TYPES:
        return _detect_content_type(contents) or normalized
    return normalized


def _detect_content_type(contents: bytes) -> str | None:
    if contents[:4] == WEBP_RIFF_MARKER and contents[8:12] == WEBP_FORMAT_MARKER:
        return "image/webp"
    return next(
        (
            content_type
            for signature, content_type in FILE_SIGNATURES
            if contents.startswith(signature)
        ),
        None,
    )


def private_document_exists(storage_path: str) -> bool:
    return Path(storage_path).is_file()


def delete_private_document(storage_path: str) -> None:
    Path(storage_path).unlink(missing_ok=True)


def save_role_upgrade_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, ROLE_UPGRADE_DOCUMENTS_SUBDIR)


def delete_role_upgrade_document(storage_path: str) -> None:
    delete_private_document(storage_path)


def copy_role_upgrade_document(storage_path: str, private_upload_dir: str) -> str | None:
    source = Path(storage_path)
    if not source.is_file():
        return None
    return _write_private_file(
        source.read_bytes(), private_upload_dir, ROLE_UPGRADE_DOCUMENTS_SUBDIR, source.suffix
    )


def upload_content_type(file: UploadFile) -> str:
    head = file.file.read(SIGNATURE_PROBE_BYTES)
    file.file.seek(0)
    return _resolve_content_type(file.content_type, head)


def upload_size_bytes(file: UploadFile) -> int:
    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    file.file.seek(0)
    return size


def save_business_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, BUSINESS_DOCUMENTS_SUBDIR)


def save_aadhaar_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, AADHAAR_DOCUMENTS_SUBDIR)


def save_vehicle_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, VEHICLE_DOCUMENTS_SUBDIR)


def save_seller_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, SELLER_DOCUMENTS_SUBDIR)


def save_farm_document(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_document(file, private_upload_dir, FARM_FILES_SUBDIR)


def save_delivery_proof(file: UploadFile, private_upload_dir: str) -> str:
    storage_path, _, _ = _save_private_upload(
        file,
        private_upload_dir,
        DELIVERY_PROOFS_SUBDIR,
        ALLOWED_DELIVERY_PROOF_TYPES,
        MAX_DELIVERY_PROOF_BYTES,
        StorageMessages.INVALID_PROOF_TYPE,
        StorageMessages.PROOF_TOO_LARGE,
    )
    return storage_path


def save_deal_image(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    return _save_private_upload(
        file,
        private_upload_dir,
        DEAL_IMAGES_SUBDIR,
        ALLOWED_POST_IMAGE_TYPES,
        MAX_POST_IMAGE_BYTES,
        StorageMessages.INVALID_IMAGE_TYPE,
        StorageMessages.IMAGE_TOO_LARGE,
    )


def save_direct_message_media(file: UploadFile, private_upload_dir: str) -> tuple[str, str, int]:
    contents = file.file.read()
    content_type = _resolve_content_type(file.content_type, contents)
    if content_type in ALLOWED_POST_IMAGE_TYPES:
        max_bytes, too_large_message = MAX_POST_IMAGE_BYTES, StorageMessages.IMAGE_TOO_LARGE
        extension = ALLOWED_POST_IMAGE_TYPES[content_type]
    elif content_type in ALLOWED_POST_VIDEO_TYPES:
        max_bytes, too_large_message = MAX_POST_VIDEO_BYTES, StorageMessages.VIDEO_TOO_LARGE
        extension = ALLOWED_POST_VIDEO_TYPES[content_type]
    else:
        raise BusinessRuleError(StorageMessages.INVALID_CHAT_MEDIA_TYPE)
    if len(contents) > max_bytes:
        raise BusinessRuleError(too_large_message)
    storage_path = _write_private_file(
        contents, private_upload_dir, DIRECT_MESSAGE_MEDIA_SUBDIR, extension
    )
    return storage_path, content_type, len(contents)
