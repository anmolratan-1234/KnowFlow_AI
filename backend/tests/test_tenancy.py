"""The X-Organization-ID header is a selector, never proof of access (used by Phase 3+ endpoints)."""
import pytest
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from common.tenancy import IsActiveOrgMember

pytestmark = pytest.mark.django_db

@api_view(["GET"])
@permission_classes([IsActiveOrgMember])
def _probe(request):
    return Response({"role": request.membership.role})

def _call(user, org_id=None):
    req = APIRequestFactory().get("/probe/", **({"HTTP_X_ORGANIZATION_ID": str(org_id)} if org_id else {}))
    force_authenticate(req, user=user)
    return _probe(req)

def test_member_resolves_role(make_user, make_org):
    u = make_user(); org = make_org("Org", {u: "MANAGER"})
    r = _call(u, org.id)
    assert r.status_code == 200 and r.data == {"role": "MANAGER"}

def test_forged_org_header_is_404(make_user, make_org):
    u, other = make_user("u@x.com"), make_user("o@x.com")
    make_org("Mine", {u: "ADMIN"}); foreign = make_org("Theirs", {other: "ADMIN"})
    assert _call(u, foreign.id).status_code == 404

def test_missing_header_is_400(make_user):
    assert _call(make_user()).status_code == 400
