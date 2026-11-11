"""Comprehensive tests for multi-user authentication, RBAC enforcement, and user management."""

from __future__ import annotations

from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminSession, AdminUser, UserRole
from app.auth.security import hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.main import create_app


@pytest.fixture
def rbac_client():
    """Create a TestClient with an isolated in-memory SQLite database for RBAC tests."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    app = create_app()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        client.db_factory = TestingSessionLocal
        yield client
    app.dependency_overrides.clear()


def _setup_initial_admin(client: TestClient, username: str = "root_admin", password: str = "RootPassword2026!") -> Dict[str, str]:
    """Helper to perform initial setup and return auth cookies/headers."""
    settings = get_settings()
    resp = client.post(
        "/api/v1/auth/setup",
        json={"username": username, "password": password, "full_name": "Root Administrator"},
    )
    assert resp.status_code == 201
    csrf_token = resp.json()["csrf_token"]
    cookie = client.cookies.get(settings.SESSION_COOKIE_NAME)
    return {
        "cookie": cookie,
        "csrf_token": csrf_token,
        "username": username,
        "password": password,
    }


def _login_as(client: TestClient, username: str, password: str) -> Tuple[str, str]:
    """Helper to log in as a specific user and return (session_cookie, csrf_token)."""
    settings = get_settings()
    client.cookies.clear()
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, f"Login failed for {username}: {resp.text}"
    csrf_token = resp.json()["csrf_token"]
    cookie = client.cookies.get(settings.SESSION_COOKIE_NAME)
    return cookie, csrf_token


class TestInitialSetupAndAdminRole:
    def test_initial_setup_creates_admin_user(self, rbac_client: TestClient) -> None:
        """Verify initial administrator setup assigns ADMIN role, active status, and optional full name."""
        auth_info = _setup_initial_admin(rbac_client)
        resp = rbac_client.get("/api/v1/auth/me")
        assert resp.status_code == 200
        data = resp.json()
        assert data["authenticated"] is True
        user = data["user"]
        assert user["username"] == "root_admin"
        assert user["role"] == "ADMIN"
        assert user["is_active"] is True
        assert user["full_name"] == "Root Administrator"

    def test_initial_setup_locked_when_admin_exists(self, rbac_client: TestClient) -> None:
        """Verify setup flow is permanently locked once an administrator exists."""
        _setup_initial_admin(rbac_client)

        resp = rbac_client.get("/api/v1/auth/setup-status")
        assert resp.status_code == 200
        assert resp.json() == {"setup_required": False}

        # Attempt to rerun setup
        second_setup = rbac_client.post(
            "/api/v1/auth/setup",
            json={"username": "imposter_admin", "password": "ImposterPass2026!"},
        )
        assert second_setup.status_code == 409
        assert "already configured" in second_setup.json()["detail"]


class TestUserManagementAPI:
    def test_unauthenticated_cannot_access_user_management(self, rbac_client: TestClient) -> None:
        """Unauthenticated requests to /api/v1/users must return 401."""
        assert rbac_client.get("/api/v1/users/").status_code == 401
        assert rbac_client.post("/api/v1/users/", json={}).status_code == 401
        assert rbac_client.get("/api/v1/users/1").status_code == 401
        assert rbac_client.patch("/api/v1/users/1", json={}).status_code == 401

    def test_admin_can_create_operator_and_developer(self, rbac_client: TestClient) -> None:
        """Admin can create new user accounts with roles OPERATOR and DEVELOPER."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Create Operator
        op_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "op_alice",
                "password": "AliceOperatorPass2026!",
                "role": "OPERATOR",
                "full_name": "Alice Operator",
            },
        )
        assert op_resp.status_code == 201
        op_data = op_resp.json()
        assert op_data["username"] == "op_alice"
        assert op_data["role"] == "OPERATOR"
        assert op_data["is_active"] is True
        assert op_data["full_name"] == "Alice Operator"
        assert "password" not in op_data
        assert "password_hash" not in op_data

        # Create Developer
        dev_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "dev_bob",
                "password": "BobDeveloperPass2026!",
                "role": "DEVELOPER",
                "full_name": "Bob Developer",
            },
        )
        assert dev_resp.status_code == 201
        dev_data = dev_resp.json()
        assert dev_data["username"] == "dev_bob"
        assert dev_data["role"] == "DEVELOPER"

    def test_create_duplicate_username_returns_409(self, rbac_client: TestClient) -> None:
        """Attempting to create a user with an already existing username returns 409 Conflict."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "root_admin",
                "password": "DuplicatePassword2026!",
                "role": "OPERATOR",
            },
        )
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"]

    def test_create_duplicate_email_returns_409(self, rbac_client: TestClient) -> None:
        """Attempting to create a user with an already existing email returns 409 Conflict."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # First user with email
        resp1 = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "user_with_email",
                "email": "user@example.com",
                "password": "Password123!",
                "role": "OPERATOR",
            },
        )
        assert resp1.status_code == 201
        assert resp1.json()["email"] == "user@example.com"

        # Second user with duplicate email
        resp2 = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "another_user_email",
                "email": "USER@EXAMPLE.COM",
                "password": "Password123!",
                "role": "DEVELOPER",
            },
        )
        assert resp2.status_code == 409
        assert "already registered" in resp2.json()["detail"]

    def test_create_user_requires_csrf(self, rbac_client: TestClient) -> None:
        """Creating a user requires a valid CSRF token."""
        _setup_initial_admin(rbac_client)

        resp = rbac_client.post(
            "/api/v1/users/",
            json={
                "username": "no_csrf_user",
                "password": "ValidPassword2026!",
                "role": "DEVELOPER",
            },
        )
        assert resp.status_code == 403

    def test_create_user_requires_explicit_role(self, rbac_client: TestClient) -> None:
        """Attempting to create a user without specifying a role must be rejected with 422 (never defaults to ADMIN)."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Omit role entirely from payload
        resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "omitted_role_user",
                "password": "ValidPassword2026!",
                "full_name": "No Role User",
            },
        )
        assert resp.status_code == 422
        # Verify role is flagged in validation error
        errors = resp.json()["detail"]
        role_errors = [e for e in errors if "role" in e.get("loc", [])]
        assert len(role_errors) > 0

        # Verify no user or admin was created in the database
        db = rbac_client.db_factory()
        try:
            created = db.execute(
                select(AdminUser).where(AdminUser.username == "omitted_role_user")
            ).scalar_one_or_none()
            assert created is None
        finally:
            db.close()

    def test_create_user_rejects_invalid_role(self, rbac_client: TestClient) -> None:
        """Attempting to create a user with an unrecognised role is rejected with 422."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={
                "username": "superadmin_user",
                "password": "ValidPassword2026!",
                "role": "SUPERADMIN",
            },
        )
        assert resp.status_code == 422

    def test_database_level_insert_without_role_fails_not_null(self, rbac_client: TestClient) -> None:
        """Direct database insertion without specifying role raises IntegrityError (no privileged default)."""
        _setup_initial_admin(rbac_client)

        db = rbac_client.db_factory()
        try:
            user_without_role = AdminUser(
                username="direct_no_role",
                password_hash=hash_password("Password2026!"),
            )
            db.add(user_without_role)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        finally:
            db.close()

    def test_admin_can_list_users_with_filters(self, rbac_client: TestClient) -> None:
        """Admin can list users and filter by role and is_active status."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Create additional users
        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "user_op", "password": "Password2026!", "role": "OPERATOR"},
        )
        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "user_dev", "password": "Password2026!", "role": "DEVELOPER"},
        )

        # List all
        all_resp = rbac_client.get("/api/v1/users/")
        assert all_resp.status_code == 200
        assert len(all_resp.json()) == 3

        # Filter by role
        op_list = rbac_client.get("/api/v1/users/?role=OPERATOR")
        assert op_list.status_code == 200
        assert len(op_list.json()) == 1
        assert op_list.json()[0]["username"] == "user_op"

        dev_list = rbac_client.get("/api/v1/users/?role=DEVELOPER")
        assert dev_list.status_code == 200
        assert len(dev_list.json()) == 1
        assert dev_list.json()[0]["username"] == "user_dev"

        # Filter by is_active
        active_list = rbac_client.get("/api/v1/users/?is_active=true")
        assert active_list.status_code == 200
        assert len(active_list.json()) == 3

    def test_admin_can_get_and_patch_user(self, rbac_client: TestClient) -> None:
        """Admin can view single user and update their attributes."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        create_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "patch_me", "password": "Password2026!", "role": "DEVELOPER"},
        )
        user_id = create_resp.json()["id"]

        # GET by ID
        get_resp = rbac_client.get(f"/api/v1/users/{user_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["username"] == "patch_me"

        # PATCH update role and full_name
        patch_resp = rbac_client.patch(
            f"/api/v1/users/{user_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"role": "OPERATOR", "full_name": "Patched Operator"},
        )
        assert patch_resp.status_code == 200
        updated = patch_resp.json()
        assert updated["role"] == "OPERATOR"
        assert updated["full_name"] == "Patched Operator"

    def test_admin_cannot_deactivate_last_active_admin(self, rbac_client: TestClient) -> None:
        """Attempting to deactivate the only active Administrator must return 400 Bad Request."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Get root admin ID
        me_resp = rbac_client.get("/api/v1/auth/me")
        admin_id = me_resp.json()["user"]["id"]

        resp = rbac_client.patch(
            f"/api/v1/users/{admin_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"is_active": False},
        )
        assert resp.status_code == 400
        assert "Cannot demote or deactivate the last active administrator" in resp.json()["detail"]

    def test_admin_cannot_demote_last_active_admin(self, rbac_client: TestClient) -> None:
        """Attempting to demote the only active Administrator to OPERATOR/DEVELOPER must return 400 Bad Request."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        me_resp = rbac_client.get("/api/v1/auth/me")
        admin_id = me_resp.json()["user"]["id"]

        resp = rbac_client.patch(
            f"/api/v1/users/{admin_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"role": "DEVELOPER"},
        )
        assert resp.status_code == 400
        assert "Cannot demote or deactivate the last active administrator" in resp.json()["detail"]

    def test_admin_can_demote_or_deactivate_when_multiple_admins_exist(self, rbac_client: TestClient) -> None:
        """When multiple active administrators exist, one of them can be deactivated or demoted."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Create second admin
        admin2_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "second_admin", "password": "Password2026!Admin", "role": "ADMIN"},
        )
        assert admin2_resp.status_code == 201
        admin2_id = admin2_resp.json()["id"]

        # Deactivating second admin succeeds because first admin is still active
        deactivate_resp = rbac_client.patch(
            f"/api/v1/users/{admin2_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"is_active": False},
        )
        assert deactivate_resp.status_code == 200
        assert deactivate_resp.json()["is_active"] is False


class TestRBACAccessControl:
    def test_operator_and_developer_cannot_access_user_management(self, rbac_client: TestClient) -> None:
        """Non-admin users (OPERATOR and DEVELOPER) are blocked with 403 on user management endpoints."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "op_user", "password": "Password2026!Op", "role": "OPERATOR"},
        )
        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "dev_user", "password": "Password2026!Dev", "role": "DEVELOPER"},
        )

        # Login as Operator
        _login_as(rbac_client, "op_user", "Password2026!Op")
        assert rbac_client.get("/api/v1/users/").status_code == 403

        # Login as Developer
        _login_as(rbac_client, "dev_user", "Password2026!Dev")
        assert rbac_client.get("/api/v1/users/").status_code == 403

    def test_operator_and_developer_cannot_access_admin_integrations(self, rbac_client: TestClient) -> None:
        """OPERATOR and DEVELOPER cannot modify integration settings (Admin only)."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "op_integ", "password": "Password2026!Op", "role": "OPERATOR"},
        )
        _cookie, csrf = _login_as(rbac_client, "op_integ", "Password2026!Op")

        # Operator attempts to connect Flagsmith
        fs_connect = rbac_client.post(
            "/api/v1/integrations/flagsmith/connect",
            headers={settings.CSRF_HEADER_NAME: csrf},
            json={"api_url": "https://flagsmith.example.com/api/v1", "master_api_key": "dummy_key"},
        )
        assert fs_connect.status_code == 403
        assert "Forbidden" in fs_connect.json()["detail"]

        # Operator attempts to connect Prometheus
        prom_connect = rbac_client.post(
            "/api/v1/integrations/prometheus/connect",
            headers={settings.CSRF_HEADER_NAME: csrf},
            json={"api_url": "https://prom.example.com", "auth_type": "none"},
        )
        assert prom_connect.status_code == 403

    def test_developer_cannot_evaluate_gate_or_guard(self, rbac_client: TestClient) -> None:
        """DEVELOPER cannot trigger Gate or Guard evaluations (requires OPERATOR or ADMIN)."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "dev_no_eval", "password": "Password2026!Dev", "role": "DEVELOPER"},
        )
        _cookie, csrf = _login_as(rbac_client, "dev_no_eval", "Password2026!Dev")

        # Developer attempts Gate evaluation
        gate_resp = rbac_client.post(
            "/api/v1/rollouts/dummy-rollout-id/gate/evaluate",
            headers={settings.CSRF_HEADER_NAME: csrf},
            json={},
        )
        assert gate_resp.status_code == 403
        assert "Forbidden" in gate_resp.json()["detail"]

        # Developer attempts Guard evaluation
        guard_resp = rbac_client.post(
            "/api/v1/rollouts/dummy-rollout-id/guard/evaluate",
            headers={settings.CSRF_HEADER_NAME: csrf},
            json={},
        )
        assert guard_resp.status_code == 403

        # Developer attempts Rollout creation
        create_resp = rbac_client.post(
            "/api/v1/rollouts/",
            headers={settings.CSRF_HEADER_NAME: csrf},
            json={"snapshot_id": "dummy-snap", "feature_name": "test"},
        )
        assert create_resp.status_code == 403

    def test_developer_can_view_read_only_rollouts_and_status(self, rbac_client: TestClient) -> None:
        """DEVELOPER can view rollout lists and read-only status."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "dev_reader", "password": "Password2026!Dev", "role": "DEVELOPER"},
        )
        _login_as(rbac_client, "dev_reader", "Password2026!Dev")

        # Rollout list view
        resp = rbac_client.get("/api/v1/rollouts/")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

        # Integration status read view
        fs_status = rbac_client.get("/api/v1/integrations/flagsmith/")
        assert fs_status.status_code == 200
        prom_status = rbac_client.get("/api/v1/integrations/prometheus/")
        assert prom_status.status_code == 200


class TestAccountDeactivationAndSessionRevocation:
    def test_deactivated_user_cannot_login(self, rbac_client: TestClient) -> None:
        """Deactivated accounts cannot authenticate via /login."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Create user then deactivate them
        create_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "deact_user", "password": "Password2026!Test", "role": "OPERATOR"},
        )
        user_id = create_resp.json()["id"]

        rbac_client.patch(
            f"/api/v1/users/{user_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"is_active": False},
        )

        # Attempt to log in
        login_resp = rbac_client.post(
            "/api/v1/auth/login",
            json={"username": "deact_user", "password": "Password2026!Test"},
        )
        assert login_resp.status_code == 401
        assert "Account is deactivated" in login_resp.json()["detail"]

    def test_deactivating_user_immediately_revokes_active_sessions(self, rbac_client: TestClient) -> None:
        """Deactivating an account revokes all active sessions immediately; subsequent requests fail with 401."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        # Create user
        create_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "live_user", "password": "Password2026!Live", "role": "DEVELOPER"},
        )
        user_id = create_resp.json()["id"]

        # Log in as live_user and obtain session cookie
        user_cookie, _ = _login_as(rbac_client, "live_user", "Password2026!Live")

        # Verify live_user can access /me
        assert rbac_client.get("/api/v1/auth/me").status_code == 200

        # Now admin deactivates live_user
        # Switch cookie back to admin
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, admin_info["cookie"])
        deact_resp = rbac_client.patch(
            f"/api/v1/users/{user_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"is_active": False},
        )
        assert deact_resp.status_code == 200

        # Verify database marked sessions as revoked
        db = rbac_client.db_factory()
        try:
            sessions = db.execute(
                select(AdminSession).where(AdminSession.user_id == user_id)
            ).scalars().all()
            assert len(sessions) > 0
            assert all(s.is_revoked for s in sessions)
        finally:
            db.close()

        # Switch back to deactivated user's cookie
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, user_cookie)
        me_resp = rbac_client.get("/api/v1/auth/me")
        assert me_resp.status_code == 401

    def test_admin_password_reset_revokes_active_sessions(self, rbac_client: TestClient) -> None:
        """Admin updating a user's password revokes all active sessions for that user."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        create_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "pwd_user", "password": "InitialPassword2026!", "role": "DEVELOPER"},
        )
        user_id = create_resp.json()["id"]

        user_cookie, _ = _login_as(rbac_client, "pwd_user", "InitialPassword2026!")
        assert rbac_client.get("/api/v1/auth/me").status_code == 200

        # Admin resets password
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, admin_info["cookie"])
        reset_resp = rbac_client.patch(
            f"/api/v1/users/{user_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"password": "NewResetPassword2026!"},
        )
        assert reset_resp.status_code == 200

        # User's old session cookie is now revoked
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, user_cookie)
        assert rbac_client.get("/api/v1/auth/me").status_code == 401

        # User can log in with new password
        new_cookie, _ = _login_as(rbac_client, "pwd_user", "NewResetPassword2026!")
        assert rbac_client.get("/api/v1/auth/me").status_code == 200

    def test_role_change_takes_immediate_effect(self, rbac_client: TestClient) -> None:
        """Promoting a DEVELOPER to OPERATOR allows them to perform OPERATOR actions on their next request."""
        admin_info = _setup_initial_admin(rbac_client)
        settings = get_settings()

        create_resp = rbac_client.post(
            "/api/v1/users/",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"username": "promo_user", "password": "Password2026!Promo", "role": "DEVELOPER"},
        )
        user_id = create_resp.json()["id"]

        user_cookie, user_csrf = _login_as(rbac_client, "promo_user", "Password2026!Promo")

        # Developer is initially rejected from gate evaluation with 403
        gate_resp = rbac_client.post(
            "/api/v1/rollouts/nonexistent-id/gate/evaluate",
            headers={settings.CSRF_HEADER_NAME: user_csrf},
            json={},
        )
        assert gate_resp.status_code == 403

        # Admin promotes user to OPERATOR
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, admin_info["cookie"])
        rbac_client.patch(
            f"/api/v1/users/{user_id}",
            headers={settings.CSRF_HEADER_NAME: admin_info["csrf_token"]},
            json={"role": "OPERATOR"},
        )

        # User immediately tries again with their existing session
        rbac_client.cookies.clear()
        rbac_client.cookies.set(settings.SESSION_COOKIE_NAME, user_cookie)
        gate_resp2 = rbac_client.post(
            "/api/v1/rollouts/nonexistent-id/gate/evaluate",
            headers={settings.CSRF_HEADER_NAME: user_csrf},
            json={},
        )
        # Should NOT be 403 anymore (should be 404 because rollout does not exist)
        assert gate_resp2.status_code == 404
