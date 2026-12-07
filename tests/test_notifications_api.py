"""Tests for notification dispatch service, read-state routes, and unread badge API."""

from app.models import ActivityLog, Notification
from app.services.notification_service import (
    log_activity,
    mark_all_notifications_read,
    notify_business_team,
    notify_user,
)
from tests.conftest import login_as


def test_notification_service_team_exclusion_and_activity_log(app, seeded_env):
    with app.app_context():
        created = notify_business_team(
            seeded_env["biz_a"].id,
            title="Team Notice",
            message="Shared PO update",
            exclude_user_id=seeded_env["owner_a"].id,
        )
        assert len(created) == 1
        assert created[0].user_id == seeded_env["manager_a"].id
        assert notify_user(None, "Skip", "Skip") is None

        entry = log_activity("unit_test_event", entity_type="system", details="Logged event", commit=True)
        assert ActivityLog.query.filter_by(id=entry.id).first() is not None


def test_notifications_routes_and_cross_user_read_guard(client, app, seeded_env):
    with app.app_context():
        n1 = notify_user(seeded_env["owner_a"].id, "Alert One", "First", link_url="/dashboard", commit=True)
        n2 = notify_user(seeded_env["owner_a"].id, "Alert Two", "Second", commit=True)
        n1_id, n2_id = n1.id, n2.id

    # Cross-user mark-read MUST return 403
    login_as(client, seeded_env["owner_b"].email, seeded_env["password"])
    assert client.post(f"/notifications/{n1_id}/read").status_code == 403

    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/notifications/count").get_json()["unread_count"] == 2
    assert client.get("/notifications/").status_code == 200

    assert client.post(f"/notifications/{n1_id}/read", follow_redirects=False).status_code == 302
    assert client.get("/notifications/count").get_json()["unread_count"] == 1

    assert client.post("/notifications/mark-all-read", follow_redirects=True).status_code == 200
    assert client.get("/notifications/count").get_json()["unread_count"] == 0


def test_notify_admins_dispatches_to_platform_admins(app, seeded_env):
    from app.services.notification_service import notify_admins

    with app.app_context():
        sent = notify_admins("Audit Alert", "New vendor pending verification")
        assert len(sent) >= 1
        assert all(n.user_id == seeded_env["admin"].id for n in sent)


def test_mark_read_missing_notification_returns_404(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.post("/notifications/999999/read").status_code == 404
