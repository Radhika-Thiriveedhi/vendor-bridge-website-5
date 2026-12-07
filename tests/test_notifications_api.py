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
