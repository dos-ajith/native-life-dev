from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.post_media_service import PostMediaService


def backfill_video_thumbnails() -> tuple[int, int]:
    with SessionLocal() as db:
        return PostMediaService(db).backfill_video_thumbnails(get_settings().upload_dir)


if __name__ == "__main__":
    generated, pending = backfill_video_thumbnails()
    print(f"Generated {generated} of {pending} missing post video thumbnail(s)")
