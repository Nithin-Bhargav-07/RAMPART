"""Tests for single-administrator setup, authentication, sessions, and CSRF protection."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminSession, AdminUser
from app.auth.security import hash_password, hash_session_token
from app.config import get_settings
from app.database import Base, get_db
from app.main import create_app


@pytest.fixture
def auth_client():
    """Create a TestClient with an isolated in-memory SQLite database for auth tests."""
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


class TestAdminSetupFlow:
    def test_setup_status_indicates_setup_required_initially(
        self, auth_client: TestClient
    ) -> None:
        response = auth_client.get("/api/v1/auth/setup-status")
        assert response.status_code == 200
        assert response.json() == {"setup_required": True}

    def test_initial_admin_setup_succeeds(self, auth_client: TestClient) -> None:
        payload = {
            "username": "rampart_admin",
            "password": "SuperSecretPassword123!",
        }
        response = auth_client.post("/api/v1/auth/setup", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["authenticated"] is True
        assert data["user"]["username"] == "rampart_admin"
        assert "id" in data["user"]
        assert "csrf_token" in data
        assert len(data["csrf_token"]) > 20

        # Password hash must NEVER be in response
        assert "password" not in response.text
        assert "hash" not in response.text

        # Verify session cookie was set
        settings = get_settings()
        assert settings.SESSION_COOKIE_NAME in response.cookies

        # Verify setup_required is now False
        status_resp = auth_client.get("/api/v1/auth/setup-status")
        assert status_resp.json() == {"setup_required": False}

    def test_duplicate_setup_rejected_with_conflict(
        self, auth_client: TestClient
    ) -> None:
        # First setup
        auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "admin1", "password": "Password123!"},
        )

        # Attempt second setup
        resp2 = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "admin2", "password": "Password456!"},
        )
        assert resp2.status_code == 409
        assert "already configured" in resp2.json()["detail"]

    def test_setup_validation_rejects_weak_password(
        self, auth_client: TestClient
    ) -> None:
        resp = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "admin", "password": "short"},
        )
        assert resp.status_code == 422


class TestAuthenticationAndSessions:
    def setup_admin(self, client: TestClient) -> tuple[str, str]:
        username = "secadmin"
        password = "AdminSecurePass2026!"
        client.post(
            "/api/v1/auth/setup",
            json={"username": username, "password": password},
        )
        # Clear cookies to simulate logged out state
        client.cookies.clear()
        return username, password

    def test_login_success(self, auth_client: TestClient) -> None:
        username, password = self.setup_admin(auth_client)

        resp = auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["authenticated"] is True
        assert data["user"]["username"] == username
        assert "csrf_token" in data

        settings = get_settings()
        assert settings.SESSION_COOKIE_NAME in resp.cookies

    def test_login_invalid_password_returns_401(self, auth_client: TestClient) -> None:
        username, _ = self.setup_admin(auth_client)

        resp = auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": "WrongPassword123!"},
        )
        assert resp.status_code == 401
        assert "Invalid username or password" in resp.json()["detail"]

    def test_login_unknown_user_returns_401(self, auth_client: TestClient) -> None:
        self.setup_admin(auth_client)

        resp = auth_client.post(
            "/api/v1/auth/login",
            json={"username": "non_existent_user", "password": "Password123!"},
        )
        assert resp.status_code == 401
        assert "Invalid username or password" in resp.json()["detail"]

    def test_get_current_user_me_authenticated(self, auth_client: TestClient) -> None:
        username, password = self.setup_admin(auth_client)

        # Login
        auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )

        resp = auth_client.get("/api/v1/auth/me")
        assert resp.status_code == 200
        data = resp.json()
        assert data["authenticated"] is True
        assert data["user"]["username"] == username
        assert data["csrf_token"] is not None

    def test_get_current_user_unauthenticated_returns_401(
        self, auth_client: TestClient
    ) -> None:
        self.setup_admin(auth_client)
        resp = auth_client.get("/api/v1/auth/me")
        assert resp.status_code == 401
        assert "Authentication required" in resp.json()["detail"]


class TestCsrfProtectionAndStateChanges:
    def setup_and_login(self, client: TestClient) -> tuple[str, str, str]:
        username = "csrf_user"
        password = "CsrfPassword2026!"
        setup_resp = client.post(
            "/api/v1/auth/setup",
            json={"username": username, "password": password},
        )
        csrf_token = setup_resp.json()["csrf_token"]
        return username, password, csrf_token

    def test_logout_with_valid_csrf_succeeds(self, auth_client: TestClient) -> None:
        _, _, csrf_token = self.setup_and_login(auth_client)

        settings = get_settings()
        headers = {settings.CSRF_HEADER_NAME: csrf_token}
        resp = auth_client.post("/api/v1/auth/logout", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["message"] == "Successfully logged out"

        # Subsequent authenticated calls must fail
        me_resp = auth_client.get("/api/v1/auth/me")
        assert me_resp.status_code == 401

    def test_logout_without_csrf_rejected_with_403(
        self, auth_client: TestClient
    ) -> None:
        self.setup_and_login(auth_client)

        # Missing CSRF header
        resp = auth_client.post("/api/v1/auth/logout")
        assert resp.status_code == 403
        assert "CSRF" in resp.json()["detail"]

    def test_logout_with_mismatched_csrf_rejected_with_403(
        self, auth_client: TestClient
    ) -> None:
        self.setup_and_login(auth_client)

        settings = get_settings()
        headers = {settings.CSRF_HEADER_NAME: "invalid_csrf_token_value"}
        resp = auth_client.post("/api/v1/auth/logout", headers=headers)
        assert resp.status_code == 403
        assert "CSRF" in resp.json()["detail"]

    def test_password_change_success(self, auth_client: TestClient) -> None:
        username, old_password, csrf_token = self.setup_and_login(auth_client)
        new_password = "BrandNewSecurePassword2026!"

        settings = get_settings()
        headers = {settings.CSRF_HEADER_NAME: csrf_token}
        resp = auth_client.post(
            "/api/v1/auth/password",
            json={"current_password": old_password, "new_password": new_password},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == "Password updated successfully"

        # Clear session and verify old password fails
        auth_client.cookies.clear()
        login_fail = auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": old_password},
        )
        assert login_fail.status_code == 401

        # Login with new password succeeds
        login_ok = auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": new_password},
        )
        assert login_ok.status_code == 200

    def test_password_change_wrong_current_password_fails(
        self, auth_client: TestClient
    ) -> None:
        _, _, csrf_token = self.setup_and_login(auth_client)

        settings = get_settings()
        headers = {settings.CSRF_HEADER_NAME: csrf_token}
        resp = auth_client.post(
            "/api/v1/auth/password",
            json={
                "current_password": "WrongOldPassword!",
                "new_password": "NewValidPassword123!",
            },
            headers=headers,
        )
        assert resp.status_code == 400
        assert "Current password is incorrect" in resp.json()["detail"]


class TestSessionHardeningAndSecurity:
    def test_raw_session_token_never_stored_in_database(
        self, auth_client: TestClient
    ) -> None:
        """Verify that the raw cookie session token is NEVER stored in plaintext in the database."""
        setup_resp = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "tokensec_admin", "password": "SecurePassword2026!"},
        )
        assert setup_resp.status_code == 201
        settings = get_settings()
        raw_cookie_token = auth_client.cookies.get(settings.SESSION_COOKIE_NAME)
        assert raw_cookie_token is not None

        # Inspect database records directly
        db = auth_client.db_factory()
        try:
            sessions = db.execute(select(AdminSession)).scalars().all()
            assert len(sessions) == 1
            stored_session = sessions[0]

            # The stored session_token_hash MUST NOT be the raw cookie token
            assert stored_session.session_token_hash != raw_cookie_token
            # The stored hash MUST equal the SHA-256 digest of the raw cookie token
            assert stored_session.session_token_hash == hash_session_token(raw_cookie_token)
            # Ensure raw cookie token does not appear anywhere in stored fields
            assert raw_cookie_token not in stored_session.session_token_hash
        finally:
            db.close()

    def test_multi_user_support_and_unique_username(
        self, auth_client: TestClient
    ) -> None:
        """Verify that multi-user creation is supported and duplicate usernames are rejected."""
        auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "first_admin", "password": "FirstPassword2026!"},
        )

        db = auth_client.db_factory()
        try:
            # 1. Multi-user insert succeeds
            second_user = AdminUser(
                username="second_user",
                password_hash=hash_password("SecondPassword2026!"),
                role="OPERATOR",
                is_active=True,
            )
            db.add(second_user)
            db.commit()
            db.refresh(second_user)
            assert second_user.id is not None
            assert second_user.role == "OPERATOR"

            # 2. Duplicate username is rejected by unique constraint
            duplicate_user = AdminUser(
                username="first_admin",
                password_hash=hash_password("DuplicatePassword2026!"),
                role="DEVELOPER",
            )
            db.add(duplicate_user)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        finally:
            db.close()

    def test_password_change_invalidates_other_active_sessions(
        self, auth_client: TestClient
    ) -> None:
        """Verify that changing password revokes all other active sessions while preserving current session."""
        username = "multisess_admin"
        old_password = "OldMultiPassword2026!"
        new_password = "NewMultiPassword2026!"

        # Create admin and establish Session 1
        resp1 = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": username, "password": old_password},
        )
        assert resp1.status_code == 201
        settings = get_settings()
        session1_token = auth_client.cookies.get(settings.SESSION_COOKIE_NAME)
        session1_csrf = resp1.json()["csrf_token"]

        # Establish Session 2 (e.g. from another device/browser)
        auth_client.cookies.clear()
        resp2 = auth_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": old_password},
        )
        assert resp2.status_code == 200
        session2_token = auth_client.cookies.get(settings.SESSION_COOKIE_NAME)
        assert session2_token != session1_token

        # Session 2 is currently valid
        me_resp2_before = auth_client.get("/api/v1/auth/me")
        assert me_resp2_before.status_code == 200

        # Now switch back to Session 1 and change password
        auth_client.cookies.set(settings.SESSION_COOKIE_NAME, session1_token)
        change_resp = auth_client.post(
            "/api/v1/auth/password",
            json={"current_password": old_password, "new_password": new_password},
            headers={settings.CSRF_HEADER_NAME: session1_csrf},
        )
        assert change_resp.status_code == 200

        # Session 1 remains valid
        me_resp1 = auth_client.get("/api/v1/auth/me")
        assert me_resp1.status_code == 200

        # Session 2 MUST now be rejected with 401 Unauthorized
        auth_client.cookies.set(settings.SESSION_COOKIE_NAME, session2_token)
        me_resp2_after = auth_client.get("/api/v1/auth/me")
        assert me_resp2_after.status_code == 401
        assert "Invalid or expired session" in me_resp2_after.json()["detail"]

    def test_session_expiry_enforced_and_revokes_session(
        self, auth_client: TestClient
    ) -> None:
        """Verify that expired sessions are rejected with 401 and marked as revoked."""
        auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "expire_admin", "password": "ExpirePassword2026!"},
        )
        settings = get_settings()
        raw_cookie = auth_client.cookies.get(settings.SESSION_COOKIE_NAME)
        token_hash = hash_session_token(raw_cookie)

        # Manually backdate expiration in the database
        db = auth_client.db_factory()
        try:
            session_model = (
                db.execute(
                    select(AdminSession).where(AdminSession.session_token_hash == token_hash)
                )
                .scalars()
                .one()
            )
            session_model.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            db.commit()
        finally:
            db.close()

        # Request with expired session must fail with 401
        resp = auth_client.get("/api/v1/auth/me")
        assert resp.status_code == 401
        assert "Invalid or expired session" in resp.json()["detail"]

        # Verify it has been marked revoked in database
        db = auth_client.db_factory()
        try:
            session_model = (
                db.execute(
                    select(AdminSession).where(AdminSession.session_token_hash == token_hash)
                )
                .scalars()
                .one()
            )
            assert session_model.is_revoked is True
        finally:
            db.close()

    def test_revoked_session_reuse_rejected(self, auth_client: TestClient) -> None:
        """Verify that a session token revoked via logout cannot be reused."""
        setup_resp = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "revoked_admin", "password": "RevokedPassword2026!"},
        )
        settings = get_settings()
        saved_token = auth_client.cookies.get(settings.SESSION_COOKIE_NAME)
        csrf_token = setup_resp.json()["csrf_token"]

        # Logout cleanly
        logout_resp = auth_client.post(
            "/api/v1/auth/logout",
            headers={settings.CSRF_HEADER_NAME: csrf_token},
        )
        assert logout_resp.status_code == 200

        # Attempt to reuse the saved token
        auth_client.cookies.set(settings.SESSION_COOKIE_NAME, saved_token)
        me_resp = auth_client.get("/api/v1/auth/me")
        assert me_resp.status_code == 401
        assert "Invalid or expired session" in me_resp.json()["detail"]

    def test_cookie_security_attributes(self, auth_client: TestClient) -> None:
        """Verify that authentication cookies have HttpOnly and SameSite configured."""
        resp = auth_client.post(
            "/api/v1/auth/setup",
            json={"username": "cookie_admin", "password": "CookieSecurePass2026!"},
        )
        assert resp.status_code == 201

        set_cookie_header = resp.headers.get("set-cookie", "")
        assert "HttpOnly" in set_cookie_header
        assert "SameSite=lax" in set_cookie_header.lower() or "samesite=lax" in set_cookie_header.lower()


class TestUserRegistrationAndLoginFeatures:
    """Tests for self-registration, DEVELOPER role enforcement, email login, and session handling."""

    def test_self_registration_success(self, auth_client: TestClient) -> None:
        """Verify successful user self-registration with automatic DEVELOPER role assignment."""
        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Dev User",
                "username": "dev_user1",
                "email": "dev.user@example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["authenticated"] is True
        assert data["user"]["username"] == "dev_user1"
        assert data["user"]["email"] == "dev.user@example.com"
        assert data["user"]["full_name"] == "Dev User"
        assert data["user"]["role"] == "DEVELOPER"
        assert data["user"]["is_active"] is True
        assert "csrf_token" in data

        # Check cookie
        settings = get_settings()
        assert settings.SESSION_COOKIE_NAME in auth_client.cookies
        cookie_header = resp.headers.get("set-cookie", "")
        assert "HttpOnly" in cookie_header

        # Check session restoration via /me
        me_resp = auth_client.get("/api/v1/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["user"]["username"] == "dev_user1"
        assert me_resp.json()["user"]["role"] == "DEVELOPER"

        # Check DB password hash is Argon2id
        db = auth_client.db_factory()
        try:
            user = db.execute(
                select(AdminUser).where(AdminUser.username == "dev_user1")
            ).scalar_one()
            assert user.password_hash.startswith("$argon2id$")
        finally:
            db.close()

    def test_self_registration_duplicate_username_rejected(self, auth_client: TestClient) -> None:
        """Verify that registering with an existing username (case-insensitive) returns 409 Conflict."""
        auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "First User",
                "username": "unique_user",
                "email": "first@example.com",
                "password": "Password12345!",
                "confirm_password": "Password12345!",
            },
        )

        # Attempt duplicate username with different casing
        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Second User",
                "username": "UNIQUE_USER",
                "email": "second@example.com",
                "password": "Password12345!",
                "confirm_password": "Password12345!",
            },
        )
        assert resp.status_code == 409
        assert "Username is already registered" in resp.json()["detail"]

    def test_self_registration_duplicate_email_rejected(self, auth_client: TestClient) -> None:
        """Verify that registering with an existing email (case-insensitive) returns 409 Conflict."""
        auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Original User",
                "username": "original_u",
                "email": "shared@example.com",
                "password": "Password12345!",
                "confirm_password": "Password12345!",
            },
        )

        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Another User",
                "username": "different_u",
                "email": "SHARED@example.com",
                "password": "Password12345!",
                "confirm_password": "Password12345!",
            },
        )
        assert resp.status_code == 409
        assert "Email address is already registered" in resp.json()["detail"]

    def test_self_registration_validation_errors(self, auth_client: TestClient) -> None:
        """Verify validation errors for passwords mismatch and invalid email format."""
        # Password mismatch
        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Mismatch User",
                "username": "mismatch_u",
                "email": "mismatch@example.com",
                "password": "Password123!",
                "confirm_password": "DifferentPassword123!",
            },
        )
        assert resp.status_code == 422

        # Invalid email format
        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Bad Email User",
                "username": "bademail_u",
                "email": "not-an-email",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        assert resp.status_code == 422

        # Disallow extra fields (like attempting role injection)
        resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Hacker User",
                "username": "hacker_u",
                "email": "hacker@example.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
                "role": "ADMIN",
            },
        )
        assert resp.status_code == 422

    def test_login_with_username_or_email(self, auth_client: TestClient) -> None:
        """Verify sign in succeeds using either the username or the email address."""
        reg_resp = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Dual Login User",
                "username": "dual_user",
                "email": "dual@example.com",
                "password": "DualPassword2026!",
                "confirm_password": "DualPassword2026!",
            },
        )
        assert reg_resp.status_code == 201

        # Logout first
        settings = get_settings()
        csrf_token = reg_resp.json()["csrf_token"]
        auth_client.post(
            "/api/v1/auth/logout",
            headers={settings.CSRF_HEADER_NAME: csrf_token},
        )

        # 1. Login with username
        login_resp1 = auth_client.post(
            "/api/v1/auth/login",
            json={"username": "dual_user", "password": "DualPassword2026!"},
        )
        assert login_resp1.status_code == 200
        assert login_resp1.json()["user"]["username"] == "dual_user"

        # Logout again
        csrf_token1 = login_resp1.json()["csrf_token"]
        auth_client.post(
            "/api/v1/auth/logout",
            headers={settings.CSRF_HEADER_NAME: csrf_token1},
        )

        # 2. Login with email
        login_resp2 = auth_client.post(
            "/api/v1/auth/login",
            json={"username": "dual@example.com", "password": "DualPassword2026!"},
        )
        assert login_resp2.status_code == 200
        assert login_resp2.json()["user"]["username"] == "dual_user"
        assert login_resp2.json()["user"]["email"] == "dual@example.com"

        # 3. Login with case-insensitive email
        auth_client.post(
            "/api/v1/auth/logout",
            headers={settings.CSRF_HEADER_NAME: login_resp2.json()["csrf_token"]},
        )
        login_resp3 = auth_client.post(
            "/api/v1/auth/login",
            json={"username": "DUAL@EXAMPLE.COM", "password": "DualPassword2026!"},
        )
        assert login_resp3.status_code == 200
        assert login_resp3.json()["user"]["username"] == "dual_user"



