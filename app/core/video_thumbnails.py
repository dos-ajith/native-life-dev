import logging
import subprocess
import uuid
from pathlib import Path

from app.core.storage import MEDIA_URL_PREFIX, WEBP_EXTENSION

logger = logging.getLogger(__name__)

THUMBNAIL_EXTENSION = WEBP_EXTENSION
THUMBNAIL_CODEC = "libwebp"
THUMBNAIL_WIDTH = 640
THUMBNAIL_WEBP_QUALITY = 80
PREFERRED_FRAME_SECONDS = 1.0
FIRST_FRAME_SECONDS = 0.0
FRAME_OFFSETS_SECONDS = (PREFERRED_FRAME_SECONDS, FIRST_FRAME_SECONDS)


def local_media_path(url: str, upload_dir: str) -> Path | None:
    if not url.startswith(f"{MEDIA_URL_PREFIX}/"):
        return None
    return Path(upload_dir, Path(url).name)


def _ffmpeg_command(
    ffmpeg_path: str, video_path: Path, output_path: Path, offset_seconds: float
) -> list[str]:
    return [
        ffmpeg_path,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        str(offset_seconds),
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-vf",
        f"scale={THUMBNAIL_WIDTH}:-2",
        "-c:v",
        THUMBNAIL_CODEC,
        "-quality",
        str(THUMBNAIL_WEBP_QUALITY),
        str(output_path),
    ]


def _extract_frame(
    ffmpeg_path: str,
    video_path: Path,
    output_path: Path,
    offset_seconds: float,
    timeout_seconds: float,
) -> bool:
    subprocess.run(
        _ffmpeg_command(ffmpeg_path, video_path, output_path, offset_seconds),
        check=True,
        capture_output=True,
        timeout=timeout_seconds,
    )
    return output_path.is_file() and output_path.stat().st_size > 0


def generate_video_thumbnail(
    video_url: str, upload_dir: str, ffmpeg_path: str, timeout_seconds: float
) -> str | None:
    video_path = local_media_path(video_url, upload_dir)
    if video_path is None or not video_path.is_file():
        return None
    output_path = Path(upload_dir, f"{uuid.uuid4()}{THUMBNAIL_EXTENSION}")
    try:
        for offset_seconds in FRAME_OFFSETS_SECONDS:
            if _extract_frame(
                ffmpeg_path, video_path, output_path, offset_seconds, timeout_seconds
            ):
                return f"{MEDIA_URL_PREFIX}/{output_path.name}"
    except (OSError, subprocess.SubprocessError) as error:
        logger.warning("Video thumbnail generation failed for %s: %s", video_url, error)
    output_path.unlink(missing_ok=True)
    return None
