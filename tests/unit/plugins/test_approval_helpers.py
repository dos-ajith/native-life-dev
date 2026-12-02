import uuid
from types import SimpleNamespace
from typing import Any

import pytest

from app.core.email_templates import render_plugin_approval_requested_email
from app.models.email import EmailType
from app.models.notification import NotificationType
from app.plugins import approvals, businesses, sdk
from app.plugins.versioning import CORE_API_VERSION


class FakeNotifications:
    calls: list[tuple[Any, ...]] = []

    def __init__(self, db: object) -> None:
        pass

    def notify_plugin_approval(self, *args: Any) -> None:
        FakeNotifications.calls.append(args)


class FakeEmails:
    sent: list[dict[str, Any]] = []

    def __init__(self, db: object, settings: object) -> None:
        pass

    def send(self, tasks: object, **kwargs: Any) -> None:
        FakeEmails.sent.append(kwargs)


class FakeUsers:
    approver: Any = None

    def __init__(self, db: object) -> None:
        pass

    def get_by_id(self, user_id: uuid.UUID) -> Any:
        return FakeUsers.approver


@pytest.fixture(autouse=True)
def fakes(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeNotifications.calls = []
    FakeEmails.sent = []
    FakeUsers.approver = SimpleNamespace(id=uuid.uuid4(), email="owner@example.com")
    monkeypatch.setattr(approvals, "NotificationService", FakeNotifications)
    monkeypatch.setattr(approvals, "EmailService", FakeEmails)
    monkeypatch.setattr(approvals, "UserRepository", FakeUsers)


REQUESTER = SimpleNamespace(id=uuid.uuid4(), first_name="Asha", last_name="Nair")


def test_an_approval_request_notifies_in_app_and_by_email() -> None:
    entity_id = uuid.uuid4()
    approvals.notify_approval_requested(
        object(),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
        REQUESTER,  # type: ignore[arg-type]
        FakeUsers.approver.id,
        "packages_package",
        entity_id,
        "Beach <b>Weekend</b>",
    )
    [call] = FakeNotifications.calls
    assert call[2] is NotificationType.PLUGIN_APPROVAL_REQUESTED
    assert call[4] == entity_id
    [email] = FakeEmails.sent
    assert email["email_type"] is EmailType.PLUGIN_APPROVAL_REQUESTED
    assert email["to_email"] == "owner@example.com"
    assert "<b>Weekend</b>" not in email["html_body"]
    assert "Asha Nair" in email["text_body"]


def test_no_email_is_sent_when_the_approver_has_no_address() -> None:
    FakeUsers.approver = SimpleNamespace(id=uuid.uuid4(), email=None)
    approvals.notify_approval_requested(
        object(),
        object(),
        REQUESTER,
        FakeUsers.approver.id,
        "x",
        uuid.uuid4(),
        "Item",  # type: ignore[arg-type]
    )
    assert len(FakeNotifications.calls) == 1
    assert FakeEmails.sent == []


@pytest.mark.parametrize(
    ("approved", "expected"),
    [
        (True, NotificationType.PLUGIN_APPROVAL_APPROVED),
        (False, NotificationType.PLUGIN_APPROVAL_REJECTED),
    ],
)
def test_a_decision_notifies_the_requester_with_the_note(
    approved: bool, expected: NotificationType
) -> None:
    requester_id = uuid.uuid4()
    approvals.notify_approval_decided(
        object(),
        REQUESTER,
        requester_id,
        "x",
        uuid.uuid4(),
        "Item",
        approved,
        "Fix photos",  # type: ignore[arg-type]
    )
    [call] = FakeNotifications.calls
    assert call[0] == requester_id
    assert call[2] is expected
    assert call[-1] == "Fix photos"
    assert FakeEmails.sent == []


def test_the_email_template_names_the_item() -> None:
    content = render_plugin_approval_requested_email("App", "Asha", "Trip", None, None, None)
    assert "Trip" in content.subject
    assert "waiting for your approval" in content.subject


def test_the_sdk_exports_the_new_helpers() -> None:
    for name in (
        "notify_approval_requested",
        "notify_approval_decided",
        "find_plugin_business",
        "category_slugs_for_businesses",
        "find_native_origin",
        "NativeOrigin",
    ):
        assert name in sdk.__all__
    assert sdk.SDK_VERSION == CORE_API_VERSION


def test_category_slugs_follow_the_whole_chain() -> None:
    category_id = uuid.uuid4()
    business_id = uuid.uuid4()
    missing = uuid.uuid4()

    class Businesses:
        def __init__(self, db: object) -> None:
            pass

        def get_by_id(self, found: uuid.UUID) -> Any:
            if found == business_id:
                return SimpleNamespace(id=found, category_id=category_id)
            return None

    class Categories:
        def __init__(self, db: object) -> None:
            pass

        def get_chain(self, found: uuid.UUID) -> list[Any]:
            return [SimpleNamespace(slug="business"), SimpleNamespace(slug="business-service")]

    original = (businesses.BusinessRepository, businesses.CategoryRepository)
    businesses.BusinessRepository = Businesses  # type: ignore[misc,assignment]
    businesses.CategoryRepository = Categories  # type: ignore[misc,assignment]
    try:
        result = businesses.category_slugs_for_businesses(object(), [business_id, missing])  # type: ignore[arg-type]
    finally:
        businesses.BusinessRepository, businesses.CategoryRepository = original
    assert result == {
        business_id: frozenset({"business", "business-service"}),
        missing: frozenset(),
    }
