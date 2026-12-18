from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from fastapi import UploadFile

from app.core.storage import delete_private_document

SaveFile = Callable[[UploadFile, str], tuple[str, str, int]]


@dataclass
class VerificationFileBatch:
    private_upload_dir: str
    _saved_paths: list[str] = field(default_factory=list)
    _replaced_paths: list[str] = field(default_factory=list)

    def save(self, save_file: SaveFile, file: UploadFile) -> tuple[str, str, int]:
        storage_path, content_type, size_bytes = save_file(file, self.private_upload_dir)
        self._saved_paths.append(storage_path)
        return storage_path, content_type, size_bytes

    def replace(self, storage_paths: Iterable[str]) -> None:
        self._replaced_paths.extend(storage_paths)

    def discard_saved(self) -> None:
        for storage_path in self._saved_paths:
            delete_private_document(storage_path)

    def discard_replaced(self) -> None:
        for storage_path in self._replaced_paths:
            delete_private_document(storage_path)
