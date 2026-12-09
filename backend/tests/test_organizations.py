import pytest
from apps.audit.models import AuditLog
from apps.organizations.models import Membership

pytestmark = pytest.mark.django_db
ADMIN, MANAGER, EMPLOYEE = "ADMIN", "MANAGER", "EMPLOYEE"

def test_unauthenticated_is_401():
    from rest_framework.test import APIClient
    assert APIClient().get("/api/v1/organizations/").status_code == 401

def test_create_org_makes_creator_admin_and_audits(make_user, as_user):
    u = make_user()
    r = as_user(u).post("/api/v1/organizations/", {"name": "Northstar Labs"}, format="json")
    assert r.status_code == 201 and r.json()["role"] == ADMIN and r.json()["slug"] == "northstar-labs"
    assert Membership.objects.get(user=u).role == ADMIN
    assert AuditLog.objects.filter(action="organization.created", actor=u).exists()

def test_duplicate_name_gets_unique_slug(make_user, as_user):
    c = as_user(make_user())
    c.post("/api/v1/organizations/", {"name": "Acme"}, format="json")
    assert c.post("/api/v1/organizations/", {"name": "Acme"}, format="json").json()["slug"] == "acme-2"

def test_explicit_taken_slug_is_rejected(make_user, as_user, make_org):
    make_org("Acme")
    assert as_user(make_user()).post("/api/v1/organizations/", {"name": "X", "slug": "acme"}, format="json").status_code == 400

def test_list_returns_only_my_orgs(make_user, make_org, as_user):
    a, b = make_user("a@x.com"), make_user("b@x.com")
    make_org("Org A", {a: ADMIN}); make_org("Org B", {b: ADMIN})
    names = [o["name"] for o in as_user(a).get("/api/v1/organizations/").json()["results"]]
    assert names == ["Org A"]

# ---- tenant isolation -------------------------------------------------------
def test_cross_tenant_org_detail_is_404(make_user, make_org, as_user):
    a, b = make_user("a@x.com"), make_user("b@x.com")
    org_a = make_org("Org A", {a: ADMIN}); make_org("Org B", {b: ADMIN})
    assert as_user(b).get(f"/api/v1/organizations/{org_a.id}/").status_code == 404

def test_cross_tenant_members_list_is_404(make_user, make_org, as_user):
    a, b = make_user("a@x.com"), make_user("b@x.com")
    org_a = make_org("Org A", {a: ADMIN}); make_org("Org B", {b: ADMIN})
    assert as_user(b).get(f"/api/v1/organizations/{org_a.id}/members/").status_code == 404

def test_cross_tenant_admin_cannot_modify_or_delete_membership(make_user, make_org, as_user):
    a, b, victim = make_user("a@x.com"), make_user("b@x.com"), make_user("v@x.com")
    org_a = make_org("Org A", {a: ADMIN, victim: EMPLOYEE}); make_org("Org B", {b: ADMIN})
    m = Membership.objects.get(organization=org_a, user=victim)
    c = as_user(b)
    assert c.patch(f"/api/v1/memberships/{m.id}/", {"role": ADMIN}, format="json").status_code == 404
    assert c.delete(f"/api/v1/memberships/{m.id}/").status_code == 404
    m.refresh_from_db()
    assert m.role == EMPLOYEE

def test_cross_tenant_admin_cannot_invite(make_user, make_org, as_user):
    a, b, target = make_user("a@x.com"), make_user("b@x.com"), make_user("t@x.com")
    org_a = make_org("Org A", {a: ADMIN}); make_org("Org B", {b: ADMIN})
    assert as_user(b).post(f"/api/v1/organizations/{org_a.id}/invitations/", {"email": target.email}, format="json").status_code == 404

# ---- RBAC ---------------------------------------------------------------------
def test_members_list_roles(make_user, make_org, as_user):
    adm, mgr, emp = make_user("a@x.com"), make_user("m@x.com"), make_user("e@x.com")
    org = make_org("Org", {adm: ADMIN, mgr: MANAGER, emp: EMPLOYEE})
    url = f"/api/v1/organizations/{org.id}/members/"
    assert as_user(adm).get(url).status_code == 200
    assert as_user(mgr).get(url).status_code == 200
    assert as_user(emp).get(url).status_code == 403

def test_only_admin_can_invite(make_user, make_org, as_user):
    adm, mgr, target = make_user("a@x.com"), make_user("m@x.com"), make_user("t@x.com")
    org = make_org("Org", {adm: ADMIN, mgr: MANAGER})
    url = f"/api/v1/organizations/{org.id}/invitations/"
    assert as_user(mgr).post(url, {"email": target.email}, format="json").status_code == 403
    r = as_user(adm).post(url, {"email": target.email, "role": MANAGER}, format="json")
    assert r.status_code == 201 and r.json()["status"] == "INVITED"

def test_invite_unknown_email_is_400_and_duplicate_is_409(make_user, make_org, as_user):
    adm, target = make_user("a@x.com"), make_user("t@x.com")
    org = make_org("Org", {adm: ADMIN})
    c, url = as_user(adm), f"/api/v1/organizations/{org.id}/invitations/"
    assert c.post(url, {"email": "ghost@x.com"}, format="json").status_code == 400
    assert c.post(url, {"email": target.email}, format="json").status_code == 201
    assert c.post(url, {"email": target.email}, format="json").status_code == 409

def test_invited_user_has_no_access_until_accepting(make_user, make_org, as_user):
    adm, target = make_user("a@x.com"), make_user("t@x.com")
    org = make_org("Org", {adm: ADMIN})
    m_id = as_user(adm).post(f"/api/v1/organizations/{org.id}/invitations/", {"email": target.email}, format="json").json()["id"]
    c = as_user(target)
    assert c.get(f"/api/v1/organizations/{org.id}/").status_code == 404
    assert c.post(f"/api/v1/memberships/{m_id}/accept/").status_code == 200
    assert c.get(f"/api/v1/organizations/{org.id}/").status_code == 200

def test_only_invitee_can_accept(make_user, make_org, as_user):
    adm, target, other = make_user("a@x.com"), make_user("t@x.com"), make_user("o@x.com")
    org = make_org("Org", {adm: ADMIN})
    m_id = as_user(adm).post(f"/api/v1/organizations/{org.id}/invitations/", {"email": target.email}, format="json").json()["id"]
    assert as_user(other).post(f"/api/v1/memberships/{m_id}/accept/").status_code == 404

def test_admin_cannot_force_activate_pending_invitation(make_user, make_org, as_user):
    adm, target = make_user("a@x.com"), make_user("t@x.com")
    org = make_org("Org", {adm: ADMIN})
    c = as_user(adm)
    m_id = c.post(f"/api/v1/organizations/{org.id}/invitations/", {"email": target.email}, format="json").json()["id"]
    assert c.patch(f"/api/v1/memberships/{m_id}/", {"status": "ACTIVE"}, format="json").status_code == 400

def test_role_change_is_audited(make_user, make_org, as_user):
    adm, emp = make_user("a@x.com"), make_user("e@x.com")
    org = make_org("Org", {adm: ADMIN, emp: EMPLOYEE})
    m = Membership.objects.get(organization=org, user=emp)
    assert as_user(adm).patch(f"/api/v1/memberships/{m.id}/", {"role": MANAGER}, format="json").status_code == 200
    log = AuditLog.objects.get(action="membership.updated")
    assert log.organization == org and log.metadata["before"]["role"] == EMPLOYEE and log.metadata["after"]["role"] == MANAGER

def test_last_admin_cannot_be_demoted_disabled_or_removed(make_user, make_org, as_user):
    adm = make_user("a@x.com")
    org = make_org("Org", {adm: ADMIN})
    m, c = Membership.objects.get(organization=org, user=adm), as_user(adm)
    assert c.patch(f"/api/v1/memberships/{m.id}/", {"role": EMPLOYEE}, format="json").status_code == 409
    assert c.patch(f"/api/v1/memberships/{m.id}/", {"status": "DISABLED"}, format="json").status_code == 409
    assert c.delete(f"/api/v1/memberships/{m.id}/").status_code == 409

def test_admin_can_be_demoted_when_another_admin_exists(make_user, make_org, as_user):
    a1, a2 = make_user("a1@x.com"), make_user("a2@x.com")
    org = make_org("Org", {a1: ADMIN, a2: ADMIN})
    m = Membership.objects.get(organization=org, user=a2)
    assert as_user(a1).patch(f"/api/v1/memberships/{m.id}/", {"role": EMPLOYEE}, format="json").status_code == 200

def test_me_lists_active_memberships(make_user, make_org, as_user):
    u = make_user()
    make_org("Org", {u: EMPLOYEE})
    r = as_user(u).get("/api/v1/auth/me/").json()
    assert [(m["name"], m["role"]) for m in r["memberships"]] == [("Org", EMPLOYEE)]
