"""
The login cookie's SameSite setting (AUTH_COOKIE_SAMESITE) and the origin check that
protects against CSRF when it is "none".
"""

import pytest

from app.core.config import get_settings
from tests.conftest import PASSWORD

SITE = "http://localhost:3000"  # FRONTEND_ORIGIN default
APP = "https://app.example.mn"
EVIL = "https://evil.example.com"


@pytest.fixture
def samesite_none(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "auth_cookie_samesite", "none")
    monkeypatch.setattr(s, "extra_origins", f"{APP}/")


def _login(client, make_user, origin=None):
    make_user(email="s@example.com")
    headers = {"origin": origin} if origin else {}
    return client.post(
        "/api/auth/login", json={"email": "s@example.com", "password": PASSWORD}, headers=headers
    )


def test_default_cookie_is_lax_and_not_secure_in_development(client, make_user):
    cookie = _login(client, make_user).headers["set-cookie"].lower()
    assert "samesite=lax" in cookie
    assert "secure" not in cookie
    assert "httponly" in cookie


def test_samesite_none_cookie_is_secure(client, make_user, samesite_none):
    cookie = _login(client, make_user, origin=APP).headers["set-cookie"].lower()
    assert "samesite=none" in cookie
    assert "secure" in cookie


def test_logout_clears_with_the_same_attributes(client, make_user, samesite_none):
    _login(client, make_user, origin=APP)
    cookie = client.post("/api/auth/logout", headers={"origin": APP}).headers["set-cookie"]
    assert "samesite=none" in cookie.lower()
    assert "secure" in cookie.lower()
    assert "max-age=0" in cookie.lower()


def test_samesite_none_blocks_changes_from_other_sites(client, make_user, samesite_none):
    response = _login(client, make_user, origin=EVIL)
    assert response.status_code == 403
    assert response.json() == {"detail": "forbidden_origin"}


@pytest.mark.parametrize("origin", [SITE, APP, None])
def test_samesite_none_allows_own_sites_and_apps(client, make_user, samesite_none, origin):
    # None = no Origin header: the Android / iOS app, curl.
    assert _login(client, make_user, origin=origin).status_code == 200


def test_samesite_none_still_allows_reads_from_anywhere(client, samesite_none):
    # Reads change nothing; CORS already stops other sites from seeing the answer.
    assert client.get("/api/health", headers={"origin": EVIL}).status_code == 200


def test_lax_does_not_check_origin(client, make_user):
    assert _login(client, make_user, origin=EVIL).status_code == 200


def test_allowed_origins_from_settings(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "extra_origins", " http://127.0.0.1:5555/ , https://a.mn ,")
    assert s.allowed_origins == [SITE, "http://127.0.0.1:5555", "https://a.mn"]
