import hashlib
import json

from apps.audit.models import AuditEvent
from apps.common.tenant_context import get_tenant_id

LEVV = "Levv"


def record_activity(record, action, summary, *, actor=None, actor_label="", changes=None, tenant_id=None):
    """SOC-02. Add one line to a record's activity. Lines are never edited."""
    changes = changes or {}
    payload = json.dumps({"action": action, "summary": summary, "changes": changes}, sort_keys=True, default=str)
    if not actor_label:
        actor_label = (f"{actor.first_name} {actor.last_name}".strip() or actor.email) if actor else LEVV
    from django.db import connection

    return AuditEvent.objects.create(
        actor=actor,
        tenant_id=tenant_id or get_tenant_id() or connection.tenant.id,
        action=action,
        object_type=record._meta.label_lower,
        object_id=str(record.pk),
        payload_hash=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        summary=summary,
        actor_label=actor_label,
        changes=changes,
    )


def activity_for(record):
    return AuditEvent.objects.filter(object_type=record._meta.label_lower, object_id=str(record.pk)).order_by(
        "timestamp", "id"
    )


def serialize_activity(event):
    return {
        "id": event.id,
        "at": event.timestamp,
        "action": event.action,
        "summary": event.summary,
        "by": event.actor_label or LEVV,
    }
