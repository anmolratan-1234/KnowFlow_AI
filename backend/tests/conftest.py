import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.organizations.models import Membership, Organization

PASSWORD = "Str0ng-pass-123!"
CLIENT_HDR = {"HTTP_X_KNOWFLOW_CLIENT": "web"}

@pytest.fixture
def make_user(db):
    def _make(email="user@example.com", password=PASSWORD, **kw):
        return User.objects.create_user(email=email, password=password, **kw)
    return _make

@pytest.fixture
def make_org(db):
    """Create an org and attach {user: role} as ACTIVE members."""
    def _make(name="Acme", members=None):
        org = Organization.objects.create(name=name, slug=name.lower().replace(" ", "-"))
        for user, role in (members or {}).items():
            Membership.objects.create(organization=org, user=user, role=role, status=Membership.Status.ACTIVE)
        return org
    return _make

@pytest.fixture
def as_user():
    def _client(user):
        c = APIClient()
        c.force_authenticate(user)
        return c
    return _client
