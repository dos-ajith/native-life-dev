import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import UploadFile

from app.core.exceptions import BusinessRuleError
from app.core.messages import StorageMessages
from app.plugins import media, sdk

MP4_HEADER = b"\x00\x00\x00\x18ftypmp42"
MOV_HEADER = b"\x00\x00\x00\x14ftypqt  "
PNG_HEADER = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x00"
BYTES_PER_MB = 1024 * 1024
LIMIT_BYTES = 2 * BYTES_PER_MB
PLUGIN_KEY = "packages"
SUBDIRECTORY = "business-1"


@pytest.fixture
def upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(media, "get_settings", lambda: SimpleNamespace(upload_dir=str(tmp_path)))
    return tmp_path


def _upload(contents: bytes) -> UploadFile:
    return UploadFile(file=io.BytesIO(contents), filename="clip.mp4")


def _files(upload_dir: Path) -> list[Path]:
    return [path for path in upload_dir.rglob("*") if path.is_file()]


def test_saves_an_mp4_under_the_plugin_media_tree(upload_dir: Path) -> None:
    contents = MP4_HEADER + b"x" * 1000
    stored = media.save_plugin_video(_upload(contents), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)
    assert stored.content_type == "video/mp4"
    assert stored.size_bytes == len(contents)
    assert stored.url.startswith(f"/media/plugins/{PLUGIN_KEY}/{SUBDIRECTORY}/")
    assert stored.url.endswith(".mp4")
    [saved] = _files(upload_dir)
    assert saved.read_bytes() == contents


def test_accepts_a_file_of_exactly_the_limit(upload_dir: Path) -> None:
    contents = MP4_HEADER + b"x" * (LIMIT_BYTES - len(MP4_HEADER))
    stored = media.save_plugin_video(_upload(contents), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)
    assert stored.size_bytes == LIMIT_BYTES


def test_rejects_a_file_over_the_limit_and_leaves_nothing_behind(upload_dir: Path) -> None:
    contents = MP4_HEADER + b"x" * (LIMIT_BYTES - len(MP4_HEADER) + 1)
    with pytest.raises(BusinessRuleError) as error:
        media.save_plugin_video(_upload(contents), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)
    assert error.value.message == StorageMessages.PLUGIN_VIDEO_TOO_LARGE.format(limit_mb=2)
    assert _files(upload_dir) == []


@pytest.mark.parametrize(
    "contents", [MOV_HEADER + b"x" * 50, PNG_HEADER + b"x" * 50, b"", b"\x00\x00\x00\x18ftyp"]
)
def test_rejects_files_that_are_not_mp4(upload_dir: Path, contents: bytes) -> None:
    with pytest.raises(BusinessRuleError) as error:
        media.save_plugin_video(_upload(contents), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)
    assert error.value.message == StorageMessages.PLUGIN_INVALID_VIDEO_TYPE
    assert _files(upload_dir) == []


def test_ignores_the_declared_content_type(upload_dir: Path) -> None:
    upload = UploadFile(
        file=io.BytesIO(PNG_HEADER + b"x" * 50),
        filename="clip.mp4",
        headers={"content-type": "video/mp4"},  # type: ignore[arg-type]
    )
    with pytest.raises(BusinessRuleError):
        media.save_plugin_video(upload, PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)


@pytest.mark.parametrize(("key", "subdirectory"), [("../x", SUBDIRECTORY), (PLUGIN_KEY, "a/b")])
def test_rejects_unsafe_path_segments(upload_dir: Path, key: str, subdirectory: str) -> None:
    with pytest.raises(ValueError):
        media.save_plugin_video(_upload(MP4_HEADER + b"x"), key, subdirectory, LIMIT_BYTES)
    assert _files(upload_dir) == []


def test_delete_removes_the_stored_video(upload_dir: Path) -> None:
    stored = media.save_plugin_video(
        _upload(MP4_HEADER + b"x" * 10), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES
    )
    media.delete_plugin_video(stored.url)
    assert _files(upload_dir) == []


def test_delete_ignores_urls_outside_the_plugin_tree(upload_dir: Path) -> None:
    outside = upload_dir / "keep.mp4"
    outside.write_bytes(b"keep")
    media.delete_plugin_video("/media/keep.mp4")
    media.delete_plugin_video(f"/media/plugins/{PLUGIN_KEY}/../../keep.mp4")
    assert outside.exists()


def test_image_saving_still_works_after_the_refactor(upload_dir: Path) -> None:
    png = PNG_HEADER + b"x" * 100
    stored = media.save_plugin_image(_upload(png), PLUGIN_KEY, SUBDIRECTORY, LIMIT_BYTES)
    assert stored.content_type == "image/png"
    assert stored.url.endswith(".png")
    assert [path.read_bytes() for path in _files(upload_dir)] == [png]


def test_sdk_exports_the_video_helpers() -> None:
    assert sdk.save_plugin_video is media.save_plugin_video
    assert sdk.delete_plugin_video is media.delete_plugin_video
    assert sdk.StoredVideo is media.StoredVideo
