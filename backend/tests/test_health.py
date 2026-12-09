import pytest
from rest_framework.test import APIClient

@pytest.mark.django_db
def test_live():
    r = APIClient().get("/health/live/")
    assert r.status_code == 200 and r.json() == {"status": "ok"}

@pytest.mark.django_db
def test_ready_reports_db():
    r = APIClient().get("/health/ready/")
    assert r.status_code == 200 and r.json()["database"] == "ok"

def test_capabilities_exposes_no_secrets(settings):
    settings.GEMINI_API_KEY = "super-secret"
    body = APIClient().get("/api/v1/system/capabilities/").content.decode()
    assert "super-secret" not in body
