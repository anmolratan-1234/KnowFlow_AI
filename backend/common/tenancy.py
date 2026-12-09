"""Tenant resolution. The client-supplied organization id is only a *selector*:
authorization always comes from an ACTIVE membership row for the authenticated user."""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission

ORG_HEADER = "X-Organization-ID"

def require_membership(user, org_id, roles=None):
    """Return the user's ACTIVE membership in org_id.
    Non-members get 404 (no disclosure that the org exists); members lacking a role get 403."""
    from apps.organizations.models import Membership
    try:
        membership = Membership.objects.select_related("organization").get(
            organization_id=org_id, user=user, status=Membership.Status.ACTIVE)
    except (Membership.DoesNotExist, DjangoValidationError, ValueError):
        raise NotFound()
    if roles and membership.role not in roles:
        raise PermissionDenied("Your role does not allow this action.")
    return membership

class IsActiveOrgMember(BasePermission):
    """For tenant-scoped endpoints that take the org from the X-Organization-ID header.
    Set `required_roles = {...}` on the view to restrict by role. Sets request.membership."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        org_id = request.headers.get(ORG_HEADER)
        if not org_id:
            raise ValidationError({"organization": f"{ORG_HEADER} header is required."})
        request.membership = require_membership(request.user, org_id, getattr(view, "required_roles", None))
        return True
