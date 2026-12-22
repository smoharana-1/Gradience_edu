from typing import Any

from django.http import HttpRequest

from .models import AuditLog


def get_client_ip(request: HttpRequest | None) -> str | None:
    if request is None:
        return None
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    request: HttpRequest | None = None,
    actor=None,
    action: str,
    target_type: str = "",
    target_id: Any = "",
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Record a security/activity event in the audit log."""
    resolved_actor = actor if getattr(actor, "is_authenticated", False) else None
    return AuditLog.objects.create(
        actor=resolved_actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id != "" else "",
        ip_address=get_client_ip(request),
        metadata=metadata or {},
    )
