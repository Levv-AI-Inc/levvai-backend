"""The moves Levv makes when time passes: an offer runs out, a supplier is
reminded, a shift goes At risk or is Not filled.

``run_due`` is idempotent. The shift pages call it before they read, so the
screens are right without a scheduler; ``manage.py run_shift_clock`` runs it
for every tenant from Cloud Scheduler.
"""

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_activity
from apps.notifications.services import notify
from apps.shifts import services
from apps.shifts.models import Shift, ShiftOffer, SupplierRequest


def _claim(queryset):
    """Lock one due row; another request already holding it means skip it."""
    return queryset.select_for_update(skip_locked=True).first()


def run_due(now=None):
    now = now or timezone.now()
    moved = 0

    # One person asked: no answer in time goes back to the team (SHF-37).
    due_offers = ShiftOffer.objects.filter(kind=ShiftOffer.KIND_ONE, answer=ShiftOffer.ANSWER_PENDING, answer_by__lte=now)
    for offer_id in list(due_offers.values_list("id", flat=True)):
        with transaction.atomic():
            offer = _claim(due_offers.filter(pk=offer_id))
            if offer is None:
                continue
            offer.answer = ShiftOffer.ANSWER_EXPIRED
            offer.answered_at = now
            offer.save(update_fields=["answer", "answered_at"])
            shift = offer.shift
            if shift.status == Shift.STATUS_OPEN:
                minutes = shift.routing.get("offer_one_minutes")
                within = f"in {minutes} minutes" if minutes else "in time"
                record_activity(shift, "expired", f"{offer.worker.full_name} did not answer {within}.")
                services.back_with_team(shift, f"{offer.worker.full_name} did not answer {within}.", now, event="offer.expired")
            moved += 1

    # Offer to all: when the time runs out with nobody, back to the team.
    due_all = Shift.objects.filter(status=Shift.STATUS_OPEN, stage=Shift.STAGE_OFFERED_ALL, stage_deadline__lte=now)
    for shift_id in list(due_all.values_list("id", flat=True)):
        with transaction.atomic():
            shift = _claim(due_all.filter(pk=shift_id))
            if shift is None:
                continue
            shift.offers.filter(kind=ShiftOffer.KIND_ALL, answer=ShiftOffer.ANSWER_PENDING).update(
                answer=ShiftOffer.ANSWER_EXPIRED, answered_at=now
            )
            yes = shift.offers.filter(kind=ShiftOffer.KIND_ALL, answer=ShiftOffer.ANSWER_ACCEPTED).count()
            if yes:
                shift.stage_deadline = None
                shift.stage_note = f"Offer to all closed. {yes} said yes: pick one."
                shift.save(update_fields=["stage_deadline", "stage_note"])
            else:
                services.back_with_team(shift, "The offer to all ended with nobody.", now, event="offer.all_expired")
            moved += 1

    # A supplier that has not offered anyone is reminded once (SHF-50).
    due_requests = SupplierRequest.objects.filter(status=SupplierRequest.STATUS_OPEN, remind_at__lte=now, reminded_at__isnull=True)
    for request_id in list(due_requests.values_list("id", flat=True)):
        with transaction.atomic():
            request = _claim(due_requests.filter(pk=request_id))
            if request is None:
                continue
            request.reminded_at = now
            request.save(update_fields=["reminded_at"])
            shift = request.shift
            minutes = int((now - request.sent_at).total_seconds() // 60)
            notify(
                services.supplier_contact_ids(request.supplier_id),
                title=f"Reminder: shift to fill, {shift.site.name}, {services.when_label(shift)}",
                body="Offer a person, or tell scheduling you cannot fill it.",
                link=f"/supplier/shifts/{shift.id}",
                record=shift,
                event="supplier_request.reminded",
            )
            services._tell_team(
                shift,
                title=f"No answer yet: {request.supplier.name}",
                body=f"{request.supplier.name} was asked {minutes} minutes ago and has not offered anyone. {shift.site.name}, {services.when_label(shift)}.",
                event="supplier_request.no_answer",
            )
            record_activity(shift, "reminded", f"Levv reminded {request.supplier.name}: asked {minutes} minutes ago, nobody offered yet.")
            moved += 1

    # LIFE-62: At risk, told once.
    due_risk = Shift.objects.filter(status=Shift.STATUS_OPEN, at_risk_notified_at__isnull=True, starts_at__gt=now)
    for shift_id in list(due_risk.values_list("id", flat=True)):
        with transaction.atomic():
            shift = _claim(due_risk.filter(pk=shift_id))
            if shift is not None and services.check_at_risk(shift, now):
                moved += 1

    # LIFE-63: the start passed with nobody on it.
    due_unfilled = Shift.objects.filter(status=Shift.STATUS_OPEN, starts_at__lte=now)
    for shift_id in list(due_unfilled.values_list("id", flat=True)):
        with transaction.atomic():
            shift = _claim(due_unfilled.filter(pk=shift_id))
            if shift is not None:
                services.mark_not_filled(shift, now)
                moved += 1

    # LIFE-64: Filled to Worked once it has ended and its approved hours arrived.
    due_worked = Shift.objects.filter(status=Shift.STATUS_FILLED, ends_at__lte=now, approved_hours__isnull=False)
    for shift_id in list(due_worked.values_list("id", flat=True)):
        with transaction.atomic():
            shift = _claim(due_worked.filter(pk=shift_id))
            if shift is None:
                continue
            shift.status = Shift.STATUS_WORKED
            shift.save(update_fields=["status", "updated_at"])
            record_activity(shift, "worked", f"Approved hours arrived: {shift.approved_hours.normalize():f} h. Worked.")
            moved += 1
    return moved
