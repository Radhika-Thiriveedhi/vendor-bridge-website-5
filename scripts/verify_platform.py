"""Automated health verification probe for VendorBridge."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from extensions import db


def verify_platform() -> None:
    """Boot the TestingConfig app and verify blueprints, public routes, and security headers."""
    app = create_app("testing")
    client = app.test_client()

    with app.app_context():
        db.create_all()
        try:
            blueprints = sorted(app.blueprints.keys())
            assert len(blueprints) >= 16, f"Expected >= 16 blueprints, got {len(blueprints)}"
            print(f"[1/3] Registered {len(blueprints)} blueprints: {', '.join(blueprints)}")

            for route in ("/", "/about", "/health", "/api/stats", "/auth/login", "/auth/register", "/auth/vendor-register"):
                resp = client.get(route)
                assert resp.status_code == 200, f"Unexpected HTTP {resp.status_code} on {route}"
                assert resp.headers.get("X-Content-Type-Options") == "nosniff"
                assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
                assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
                print(f"  - {route:<24} [HTTP {resp.status_code}] OK")

            payload = client.get("/health").get_json()
            assert payload == {"status": "ok", "service": "VendorBridge"}
            stats = client.get("/api/stats").get_json()
            assert "active_businesses" in stats
            print(f"[2/3] Health & stats verified: {payload} | {stats}")
            print("[3/3] All VendorBridge system checks passed.")
        finally:
            db.session.remove()
            db.drop_all()


if __name__ == "__main__":
    verify_platform()
