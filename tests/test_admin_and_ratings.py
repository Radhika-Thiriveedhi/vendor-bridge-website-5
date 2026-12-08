"""Platform Admin, vendor ratings, notifications, and error handler tests."""

from app.models import Notification, Vendor, VendorRating
from tests.conftest import login_as


def test_admin_approves_vendor_and_views_logs(client, app, seeded_env):
    # Register a new pending vendor
    client.post(
        "/auth/vendor-register",
        data={
            "name": "New Vendor",
            "email": "pending@newv.example.com",
            "business_name": "Pending Supply LLC",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    client.get("/auth/logout")

    with app.app_context():
        pending = Vendor.query.filter_by(email="pending@newv.example.com").first()
        assert pending is not None and pending.status == "pending"
        vid = pending.id

    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    assert client.get("/dashboard/admin").status_code == 200
    assert client.get("/admin/businesses").status_code == 200
    assert client.get("/admin/activity-logs").status_code == 200

    approve_resp = client.post(f"/admin/vendors/{vid}/approve", follow_redirects=True)
    assert approve_resp.status_code == 200
    with app.app_context():
        refreshed = Vendor.query.filter_by(id=vid).first()
        assert refreshed.status == "active"
        assert refreshed.is_verified is True


def test_vendor_rating_and_notifications_flow(client, app, seeded_env):
    login_as(client, seeded_env["manager_a"].email, seeded_env["password"])
    v1_id = seeded_env["v1"].id
    rate_resp = client.post(
        f"/ratings/add/{v1_id}",
        data={
            "quality_rating": "5",
            "delivery_rating": "4",
            "communication_rating": "5",
            "order_id": "0",
            "feedback": "Very consistent thread tolerances.",
        },
        follow_redirects=True,
    )
    assert rate_resp.status_code == 200
    assert b"4.67" in rate_resp.data or b"4.7" in rate_resp.data

    with app.app_context():
        rating = VendorRating.query.filter_by(vendor_id=v1_id).first()
        assert rating is not None and rating.business_id == seeded_env["biz_a"].id

    # Vendor 1 sees the rating notification and can mark it read
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    count_data = client.get("/notifications/count").get_json()
    assert count_data["unread_count"] >= 1
    assert client.post("/notifications/mark-all-read", follow_redirects=True).status_code == 200
    with app.app_context():
        unread_after = Notification.query.filter_by(user_id=seeded_env["v1_user"].id, is_read=False).count()
        assert unread_after == 0


def test_404_error_page_renders_cleanly(client):
    resp = client.get("/nonexistent-procurement-route")
    assert resp.status_code == 404
    assert b"Record Not Found" in resp.data


def test_performance_service_clamps_scores_and_isolates_business(app, seeded_env):
    from app.services.performance_service import get_vendor_performance_metrics, submit_vendor_rating

    with app.app_context():
        rev = submit_vendor_rating(
            seeded_env["biz_a"].id, seeded_env["v1"], seeded_env["manager_a"],
            quality_rating=9, delivery_rating=0, communication_rating=4,
            feedback="Solid packaging",
        )
        assert rev.quality_rating == 5
        assert rev.delivery_rating == 1
        assert rev.rating == round((5 + 1 + 4) / 3.0, 2)

        metrics_a = get_vendor_performance_metrics(seeded_env["v1"], business_id=seeded_env["biz_a"].id)
        metrics_b = get_vendor_performance_metrics(seeded_env["v1"], business_id=seeded_env["biz_b"].id)
        assert metrics_a["rating_count"] == 1
        assert metrics_b["rating_count"] == 0


def test_vendor_metrics_fulfillment_and_on_time_calculation(app, seeded_env):
    from app.services.performance_service import get_vendor_performance_metrics

    with app.app_context():
        metrics = get_vendor_performance_metrics(seeded_env["v2"])
        assert metrics["rating_count"] == 0
        assert metrics["on_time_rate"] == 100.0
        assert metrics["fulfillment_rate"] == 0.0


def test_rating_history_views_across_roles(client, seeded_env):
    for key in ("owner_a", "v1_user", "admin"):
        login_as(client, seeded_env[key].email, seeded_env["password"])
        assert client.get("/ratings/history").status_code == 200


def test_vendor_cannot_submit_own_rating(client, seeded_env):
    login_as(client, seeded_env["v1_user"].email, seeded_env["password"])
    assert client.get(f"/ratings/add/{seeded_env['v1'].id}").status_code == 403
    assert client.get(f"/ratings/vendor/{seeded_env['v2'].id}").status_code == 403


def test_admin_console_views_and_vendor_toggle(client, app, seeded_env):
    login_as(client, seeded_env["admin"].email, seeded_env["password"])
    for route in ("/admin/users", "/admin/businesses", "/admin/vendors", "/admin/activity-logs"):
        assert client.get(route).status_code == 200

    assert client.post(f"/admin/vendors/{seeded_env['v3'].id}/toggle", follow_redirects=True).status_code == 200
    with app.app_context():
        assert Vendor.query.filter_by(id=seeded_env["v3"].id).first().status == "suspended"


def test_non_admin_denied_admin_mutations(client, seeded_env):
    login_as(client, seeded_env["owner_a"].email, seeded_env["password"])
    assert client.get("/admin/api/summary").status_code == 403
    assert client.post(f"/admin/users/{seeded_env['v1_user'].id}/toggle").status_code == 403
    assert client.post(f"/admin/businesses/{seeded_env['biz_a'].id}/status", data={"status": "suspended"}).status_code == 403
