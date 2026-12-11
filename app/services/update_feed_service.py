from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.post_repository import PostRepository, PostVisibilityScope
from app.schemas.pagination import PaginationParams
from app.schemas.update_feed import UpdateAreaSource, UpdateFeedItem
from app.services.native_area_resolver import FeedArea, NativeAreaResolver
from app.services.post_service import PostService
from app.services.user_settings_service import UserSettingsService

METERS_PER_KM = 1000
DISTANCE_KM_DECIMALS = 2


class UpdateFeedService:
    def __init__(self, db: Session) -> None:
        self._posts = PostRepository(db)
        self._areas = NativeAreaResolver(db)
        self._settings = UserSettingsService(db)
        self._post_details = PostService(db)

    def list_for(
        self, params: PaginationParams, viewer: User, temporary_village_id: UUID | None
    ) -> tuple[list[UpdateFeedItem], int]:
        areas = self._areas.required_areas(viewer, temporary_village_id)
        radius_meters = self._settings.nearby_radius_km(viewer) * METERS_PER_KM
        scope = PostVisibilityScope(
            owner_id=viewer.id,
            include_adult_content=self._settings.shows_adult_content(viewer),
            member_id=viewer.id,
        )
        rows, total = self._posts.list_for_areas(
            params, scope, [area.point for area in areas], radius_meters, joined_by=viewer.id
        )
        details = self._post_details.details_by_ids([post.id for post, _, _ in rows], viewer)
        items = [
            UpdateFeedItem.from_detail(
                details[post.id], _area_source(areas, area_rank), _rounded_km(meters)
            )
            for post, area_rank, meters in rows
        ]
        return items, total


def _area_source(areas: list[FeedArea], area_rank: int | None) -> UpdateAreaSource:
    if area_rank is None:
        return UpdateAreaSource.COMMUNITY
    return areas[area_rank].source


def _rounded_km(meters: float | None) -> float | None:
    if meters is None:
        return None
    return round(meters / METERS_PER_KM, DISTANCE_KM_DECIMALS)
