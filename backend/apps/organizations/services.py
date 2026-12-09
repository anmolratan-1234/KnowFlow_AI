from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import ValidationError

from apps.audit import services as audit
from common.exceptions import Conflict
from .models import Membership, Organization

User = get_user_model()
ADMIN, ACTIVE, INVITED, DISABLED = Membership.Role.ADMIN, Membership.Status.ACTIVE, Membership.Status.INVITED, Membership.Status.DISABLED

def _unique_slug(name):
    base = slugify(name)[:50] or "org"
    slug, i = base, 1
    while Organization.objects.filter(slug=slug).exists():
        i += 1
        slug = f"{base}-{i}"
    return slug

@transaction.atomic
def create_organization(*, user, name, slug=None):
    org = Organization.objects.create(name=name, slug=slug or _unique_slug(name))
    Membership.objects.create(organization=org, user=user, role=ADMIN, status=ACTIVE, joined_at=timezone.now())
    audit.record(action="organization.created", actor=user, organization=org,
                 resource_type="organization", resource_id=org.id)
    return org

def invite_member(*, actor, organization, email, role):
    invitee = User.objects.filter(email__iexact=email).first()
    if invitee is None:
        raise ValidationError({"email": "No registered user has this email. Ask them to register first."})
    try:
        with transaction.atomic():
            m = Membership.objects.create(organization=organization, user=invitee, role=role, status=INVITED)
            audit.record(action="membership.invited", actor=actor, organization=organization,
                         resource_type="membership", resource_id=m.id, metadata={"role": role})
    except IntegrityError:
        raise Conflict("This user is already a member or has a pending invitation.")
    return m

@transaction.atomic
def accept_invitation(*, user, membership):
    membership.status, membership.joined_at = ACTIVE, timezone.now()
    membership.save(update_fields=["status", "joined_at", "updated_at"])
    audit.record(action="membership.accepted", actor=user, organization=membership.organization,
                 resource_type="membership", resource_id=membership.id)
    return membership

def _lock_admins(org_id):
    """Serialise concurrent changes to the admin set (row locks on Postgres)."""
    return list(Membership.objects.select_for_update().filter(organization_id=org_id, role=ADMIN, status=ACTIVE))

def _guard_last_admin(membership, *, loses_admin):
    if membership.role == ADMIN and membership.status == ACTIVE and loses_admin:
        others = Membership.objects.filter(organization_id=membership.organization_id, role=ADMIN,
                                           status=ACTIVE).exclude(pk=membership.pk).count()
        if others == 0:
            raise Conflict("An organization must keep at least one active admin.")

@transaction.atomic
def update_membership(*, actor, membership, role=None, status=None):
    _lock_admins(membership.organization_id)
    membership.refresh_from_db()
    if status == ACTIVE and membership.status == INVITED:
        raise ValidationError({"status": "A pending invitation can only be accepted by the invited user."})
    new_role, new_status = role or membership.role, status or membership.status
    _guard_last_admin(membership, loses_admin=(new_role != ADMIN or new_status != ACTIVE))
    before = {"role": membership.role, "status": membership.status}
    membership.role, membership.status = new_role, new_status
    if new_status == ACTIVE and membership.joined_at is None:
        membership.joined_at = timezone.now()
    membership.save()
    audit.record(action="membership.updated", actor=actor, organization=membership.organization,
                 resource_type="membership", resource_id=membership.id,
                 metadata={"before": before, "after": {"role": new_role, "status": new_status}})
    return membership

@transaction.atomic
def remove_membership(*, actor, membership):
    _lock_admins(membership.organization_id)
    membership.refresh_from_db()
    _guard_last_admin(membership, loses_admin=True)
    audit.record(action="membership.removed", actor=actor, organization=membership.organization,
                 resource_type="membership", resource_id=membership.id,
                 metadata={"role": membership.role, "status": membership.status})
    membership.delete()
