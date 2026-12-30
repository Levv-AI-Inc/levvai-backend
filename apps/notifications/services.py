import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.accounts.models import User
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def notify(user_ids=(), *, title, body="", link="", record=None, event="", emails=(), email=True):
    """Tell each person once, in Levv and by email (rule 10)."""
    record_type, record_id = ("", "")
    if record is not None:
        record_type = record._meta.label_lower
        record_id = str(record.pk)

    created = []
    seen = set()
    users = User.objects.filter(id__in=[uid for uid in user_ids if uid])
    targets = [(user.id, user.email) for user in users]
    targets += [(None, address) for address in emails if address]
    for user_id, address in targets:
        key = user_id or address.lower()
        if key in seen:
            continue
        seen.add(key)
        note = Notification.objects.create(
            user_id=user_id,
            email=address or "",
            title=title,
            body=body,
            link=link,
            record_type=record_type,
            record_id=record_id,
            event=event,
        )
        if email and address:
            _send(note)
        created.append(note)
    return created


def _send(note):
    message = note.body
    if note.link:
        message = f"{message}\n\nOpen it in Levv: {note.link}".strip()
    try:
        send_mail(note.title, message, settings.DEFAULT_FROM_EMAIL, [note.email], fail_silently=False)
        note.emailed_at = timezone.now()
        note.save(update_fields=["emailed_at"])
    except Exception:  # email trouble never stops the move that caused it
        logger.exception("Notification email failed for %s", note.pk)


def serialize(note):
    return {
        "id": note.id,
        "title": note.title,
        "body": note.body,
        "link": note.link,
        "event": note.event,
        "record_type": note.record_type,
        "record_id": note.record_id,
        "created_at": note.created_at,
        "read": note.read_at is not None,
    }
