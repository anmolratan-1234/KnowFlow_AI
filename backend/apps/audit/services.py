from .models import AuditLog

def record(*, action, actor=None, organization=None, resource_type="", resource_id="", metadata=None):
    return AuditLog.objects.create(
        action=action, actor=actor, organization=organization,
        resource_type=resource_type, resource_id=str(resource_id or ""), metadata=metadata or {})
