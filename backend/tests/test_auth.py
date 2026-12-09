import pytest
from django.conf import settings
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from .conftest import CLIENT_HDR, PASSWORD

COOKIE = settings.REFRESH_COOKIE_NAME
pytestmark = pytest.mark.django_db

def _register(c, email="new@example.com", password=PASSWORD):
    return c.post("/api/v1/auth/register/", {"email": email, "password": password, "full_name": "New User"}, format="json")

def test_register_returns_access_and_httponly_refresh_cookie():
    r = _register(APIClient())
    assert r.status_code == 201
    assert r.json()["access"] and r.json()["user"]["email"] == "new@example.com"
    assert "refresh" not in r.json()  # refresh token must never be readable by JS
    assert r.cookies[COOKIE]["httponly"]

def test_register_rejects_duplicate_email_case_insensitively(make_user):
    make_user(email="dup@example.com")
    assert _register(APIClient(), email="DUP@example.com").status_code == 400

def test_register_rejects_weak_password():
    assert _register(APIClient(), password="12345678").status_code == 400

def test_login_success_and_audit(make_user):
    make_user(email="a@example.com")
    r = APIClient().post("/api/v1/auth/login/", {"email": "A@example.com", "password": PASSWORD}, format="json")
    assert r.status_code == 200 and r.json()["access"]
    assert AuditLog.objects.filter(action="auth.login").exists()

def test_login_failure_is_generic_401(make_user):
    make_user(email="a@example.com")
    c = APIClient()
    wrong_pw = c.post("/api/v1/auth/login/", {"email": "a@example.com", "password": "nope"}, format="json")
    no_user = c.post("/api/v1/auth/login/", {"email": "ghost@example.com", "password": "nope"}, format="json")
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json()["error"]["code"] == no_user.json()["error"]["code"]  # no account enumeration

def test_me_requires_auth_and_returns_profile():
    c = APIClient()
    assert c.get("/api/v1/auth/me/").status_code == 401
    access = _register(c).json()["access"]
    r = c.get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {access}")
    assert r.status_code == 200 and r.json()["email"] == "new@example.com" and r.json()["memberships"] == []

def test_refresh_requires_client_header():
    c = APIClient()
    _register(c)
    assert c.post("/api/v1/auth/refresh/").status_code == 403

def test_refresh_rotates_and_old_token_is_rejected():
    c = APIClient()
    _register(c)
    old = c.cookies[COOKIE].value
    r = c.post("/api/v1/auth/refresh/", **CLIENT_HDR)
    assert r.status_code == 200 and r.json()["access"]
    assert c.cookies[COOKIE].value != old
    c.cookies[COOKIE] = old  # replay the rotated-out token
    assert c.post("/api/v1/auth/refresh/", **CLIENT_HDR).status_code == 401

def test_refresh_without_cookie_is_401():
    assert APIClient().post("/api/v1/auth/refresh/", **CLIENT_HDR).status_code == 401

def test_logout_blacklists_refresh_token():
    c = APIClient()
    _register(c)
    token = c.cookies[COOKIE].value
    assert c.post("/api/v1/auth/logout/", **CLIENT_HDR).status_code == 204
    c.cookies[COOKIE] = token
    assert c.post("/api/v1/auth/refresh/", **CLIENT_HDR).status_code == 401

def test_change_password_revokes_other_sessions(make_user):
    make_user(email="a@example.com")
    c1, c2 = APIClient(), APIClient()
    for c in (c1, c2):
        c.post("/api/v1/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json")
    access = c1.post("/api/v1/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json").json()["access"]
    r = c1.post("/api/v1/auth/password/change/", {"old_password": PASSWORD, "new_password": "An0ther-Str0ng-pw!"},
                format="json", HTTP_AUTHORIZATION=f"Bearer {access}")
    assert r.status_code == 200
    assert c2.post("/api/v1/auth/refresh/", **CLIENT_HDR).status_code == 401  # other device is signed out

def test_change_password_wrong_old_password(make_user):
    make_user(email="a@example.com")
    c = APIClient()
    access = c.post("/api/v1/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json").json()["access"]
    r = c.post("/api/v1/auth/password/change/", {"old_password": "bad", "new_password": "An0ther-Str0ng-pw!"},
               format="json", HTTP_AUTHORIZATION=f"Bearer {access}")
    assert r.status_code == 400
