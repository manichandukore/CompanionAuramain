import pytest
from fastapi import status
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Ensure in-memory rate limiter is cleared between test cases."""
    auth_rate_limiter.clear()
    yield
    auth_rate_limiter.clear()


def test_registration_success(client):
    """Register new senior citizen; verify profile created, tokens issued, and HttpOnly cookie set."""
    payload = {
        "name": "Devaki Nandan",
        "email": "devaki.nandan@example.com",
        "phone": "+91 98765 12340",
        "age": 70,
        "gender": "Male",
        "city": "Lucknow",
        "password": "SecurePassword2026#",
        "caregiverName": "Suresh Nandan",
        "caregiverPhone": "+91 98765 99999",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "accessToken" in data
    assert data["tokenType"] == "bearer"
    assert data["user"]["name"] == "Devaki Nandan"
    assert data["user"]["email"] == "devaki.nandan@example.com"
    assert data["user"]["primaryCaregiver"]["name"] == "Suresh Nandan"

    # Verify HttpOnly cookie
    assert settings.REFRESH_TOKEN_COOKIE_NAME in response.cookies


def test_registration_duplicate_email(client, seeded_db):
    """Registration with existing email returns 400 Bad Request."""
    payload = {
        "name": "Another Demo User",
        "email": "senior@example.com",
        "phone": "+91 99999 88888",
        "age": 68,
        "gender": "Female",
        "city": "Delhi",
        "password": "Password123#",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "email address already exists" in response.json()["detail"]


def test_registration_duplicate_phone(client, seeded_db):
    """Registration with existing phone returns 400 Bad Request."""
    payload = {
        "name": "Another Elder",
        "email": "new.elder@example.com",
        "phone": "+91 00000 00000",
        "age": 68,
        "gender": "Female",
        "city": "Delhi",
        "password": "Password123#",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "phone number already exists" in response.json()["detail"]


def test_registration_validation_errors(client):
    """Underage (<45) and short password (<8) fail Pydantic validation."""
    payload = {
        "name": "Young Person",
        "email": "young@example.com",
        "phone": "+91 99999 00000",
        "age": 30,
        "gender": "Male",
        "city": "Mumbai",
        "password": "short",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_login_success_email(client, seeded_db):
    """Senior can authenticate with email and receives access token and HttpOnly refresh cookie."""
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "accessToken" in data
    assert data["user"]["name"] == "Demo User"
    assert settings.REFRESH_TOKEN_COOKIE_NAME in response.cookies


def test_login_success_phone(client, seeded_db):
    """Senior can authenticate using registered mobile phone number."""
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "+91 00000 00000", "password": "Demo-Only-Change-Me!"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["user"]["name"] == "Demo User"


def test_login_invalid_password(client, seeded_db):
    """Invalid password returns 401 Unauthorized."""
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "WrongPassword999"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert "Invalid credentials" in response.json()["detail"]


def test_login_nonexistent_user(client):
    """Non-existent identifier returns 401 Unauthorized."""
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "nonexistent@example.com", "password": "Password123#"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_rate_limiting(client, seeded_db):
    """Brute force attempt triggers HTTP 429 Too Many Requests after threshold."""
    for _ in range(5):
        res = client.post(
            "/api/v1/auth/login",
            json={"identifier": "senior@example.com", "password": "BadPassword"},
        )
        assert res.status_code == status.HTTP_401_UNAUTHORIZED

    # 6th attempt must trigger rate limiter
    blocked_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "BadPassword"},
    )
    assert blocked_res.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert "Rate limit exceeded" in blocked_res.json()["detail"]
    assert "Retry-After" in blocked_res.headers


def test_token_refresh_via_cookie(client, seeded_db):
    """Rotate and issue new access token using HttpOnly refresh cookie."""
    # 1. Login to receive cookie
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    refresh_cookie = login_res.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    assert refresh_cookie is not None

    # 2. Call refresh endpoint
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        cookies={settings.REFRESH_TOKEN_COOKIE_NAME: refresh_cookie},
    )
    assert refresh_res.status_code == status.HTTP_200_OK
    data = refresh_res.json()
    assert "accessToken" in data
    assert data["tokenType"] == "bearer"

    # Verify cookie rotation
    new_cookie = refresh_res.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    assert new_cookie is not None
    assert new_cookie != refresh_cookie


def test_token_refresh_invalid_or_revoked(client):
    """Calling /auth/refresh with an invalid or revoked token returns 401."""
    res = client.post(
        "/api/v1/auth/refresh",
        cookies={settings.REFRESH_TOKEN_COOKIE_NAME: "invalid.corrupted.token"},
    )
    assert res.status_code == status.HTTP_401_UNAUTHORIZED


def test_logout_revokes_token_and_clears_cookie(client, seeded_db):
    """Logout invalidates refresh token and clears HttpOnly cookie."""
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    refresh_cookie = login_res.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)

    logout_res = client.post(
        "/api/v1/auth/logout",
        cookies={settings.REFRESH_TOKEN_COOKIE_NAME: refresh_cookie},
    )
    assert logout_res.status_code == status.HTTP_200_OK
    assert logout_res.json()["success"] is True

    # Subsequent refresh with revoked cookie must fail
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        cookies={settings.REFRESH_TOKEN_COOKIE_NAME: refresh_cookie},
    )
    assert refresh_res.status_code == status.HTTP_401_UNAUTHORIZED


def test_password_reset_flow(client, seeded_db):
    """Complete forgot password -> reset password -> login with new password cycle."""
    # 1. Dispatch forgot password
    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"identifier": "senior@example.com"},
    )
    assert forgot_res.status_code == status.HTTP_200_OK
    forgot_data = forgot_res.json()
    assert forgot_data["success"] is True
    # In development/test mode, debugResetToken is provided
    reset_token = forgot_data["debugResetToken"]
    assert reset_token is not None

    # 2. Reset password
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "newPassword": "NewDemo UserPassword2026#"},
    )
    assert reset_res.status_code == status.HTTP_200_OK
    assert reset_res.json()["success"] is True

    # 3. Old password fails
    old_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert old_login.status_code == status.HTTP_401_UNAUTHORIZED

    # 4. New password succeeds
    new_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "NewDemo UserPassword2026#"},
    )
    assert new_login.status_code == status.HTTP_200_OK


def test_password_reset_invalid_token(client):
    """Resetting with an invalid token returns 400 Bad Request."""
    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "invalid_fake_reset_token_xyz", "newPassword": "NewPassword123#"},
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST


def test_get_me_profile(client, seeded_db):
    """GET /api/v1/users/me returns authenticated elder's profile."""
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    token = login_res.json()["accessToken"]

    res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["name"] == "Demo User"
    assert data["primaryCaregiver"]["name"] == "Caregiver Example"
    assert data["preferences"]["fontSize"] == "normal"


def test_patch_me_profile(client, seeded_db):
    """PATCH /api/v1/users/me updates profile fields."""
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    token = login_res.json()["accessToken"]

    update_payload = {
        "name": "Demo User (Updated)",
        "city": "South Delhi",
        "caregiverPhone": "+91 98101 00000",
    }
    patch_res = client.patch(
        "/api/v1/users/me",
        json=update_payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    updated_data = patch_res.json()
    assert updated_data["name"] == "Demo User (Updated)"
    assert updated_data["city"] == "South Delhi"
    assert updated_data["primaryCaregiver"]["phone"] == "+91 98101 00000"


def test_get_and_patch_preferences(client, seeded_db):
    """GET and PATCH /api/v1/users/me/preferences manage elder accessibility options."""
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    token = login_res.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. GET preferences
    get_res = client.get("/api/v1/users/me/preferences", headers=headers)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["fontSize"] == "normal"

    # 2. PATCH preferences
    patch_res = client.patch(
        "/api/v1/users/me/preferences",
        json={"fontSize": "large", "highContrast": True, "voiceHints": False},
        headers=headers,
    )
    assert patch_res.status_code == status.HTTP_200_OK
    data = patch_res.json()
    assert data["fontSize"] == "large"
    assert data["highContrast"] is True
    assert data["voiceHints"] is False


def test_user_isolation(client):
    """User A's Bearer token strictly accesses User A's data and cannot read/modify User B."""
    # Register User A
    user_a_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Elder Alpha",
            "email": "alpha@example.com",
            "phone": "+91 98000 11111",
            "age": 67,
            "gender": "Male",
            "city": "Delhi",
            "password": "PasswordAlpha1#",
        },
    )
    token_a = user_a_res.json()["accessToken"]

    # Register User B
    user_b_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Elder Beta",
            "email": "beta@example.com",
            "phone": "+91 98000 22222",
            "age": 75,
            "gender": "Female",
            "city": "Chandigarh",
            "password": "PasswordBeta1#",
        },
    )
    token_b = user_b_res.json()["accessToken"]

    # User A accesses /users/me -> gets Alpha
    me_a = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token_a}"})
    assert me_a.json()["name"] == "Elder Alpha"
    assert me_a.json()["email"] == "alpha@example.com"

    # User B accesses /users/me -> gets Beta
    me_b = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token_b}"})
    assert me_b.json()["name"] == "Elder Beta"
    assert me_b.json()["email"] == "beta@example.com"

    # User A updates profile -> only Alpha is modified
    client.patch(
        "/api/v1/users/me",
        json={"name": "Elder Alpha Updated"},
        headers={"Authorization": f"Bearer {token_a}"},
    )

    # Verify Beta is completely unchanged
    check_b = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token_b}"})
    assert check_b.json()["name"] == "Elder Beta"

