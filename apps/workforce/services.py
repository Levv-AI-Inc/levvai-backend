"""Facts about a worker that the rules read: what they hold on a day, when
they are free, their hours in the pay period, the sites they know, and
whether they are cleared. Everything is worked out from records each time;
nothing here is a switch someone keeps up to date (WKR-31).
"""

import re
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils import timezone

from apps.policies.models import WorkflowRequirement
from apps.tenancy.services import local_now, policy, tenant_timezone
from apps.workforce.models import ScheduleBlock, SiteKnowledge, TimeOff, Worker, WorkerProof


# --- Proofs and qualifications -------------------------------------------------


def current_proofs(worker):
    """The proof in force for each requirement: the newest that was not replaced."""
    latest = {}
    for proof in worker.proofs.filter(replaced_by__isnull=True).select_related("requirement").order_by("uploaded_at", "id"):
        latest[proof.requirement_id] = proof
    return latest


def proof_state(proof, on_day=None):
    """Held, Waiting for the supplier, Sent back, Expired (WKR-32)."""
    on_day = on_day or local_now().date()
    if proof is None:
        return "not_held"
    if proof.sent_back_reason:
        return "sent_back"
    if proof.valid_until and proof.valid_until < on_day:
        return "expired"
    if proof.source == WorkerProof.SOURCE_WORKER and not proof.confirmed_at:
        return "waiting"
    return "held"


def holds_on(worker, requirement_ids, on_day, proofs=None):
    """Which of the requirements the worker holds on that day. A proof past
    its date counts as not held from that day (WKR-26)."""
    proofs = proofs if proofs is not None else current_proofs(worker)
    held, missing = [], []
    for requirement_id in requirement_ids:
        proof = proofs.get(requirement_id)
        if proof_state(proof, on_day) == "held":
            held.append(requirement_id)
        else:
            missing.append((requirement_id, proof))
    return held, missing


def cleared_until(worker, proofs=None):
    """SHF-04. The date the first needed proof runs out."""
    proofs = proofs if proofs is not None else current_proofs(worker)
    needed = WorkflowRequirement.objects.filter(needed_to_clear=True, is_active=True).values_list("id", flat=True)
    dates = [proofs[rid].valid_until for rid in needed if rid in proofs and proofs[rid].valid_until]
    return min(dates) if dates else None


def is_cleared_on(worker, on_day, proofs=None):
    """A supplier's worker can be offered only while Cleared and with nothing
    needed expired on the day of the shift."""
    if worker.is_own_staff:
        return True
    if worker.clear_status != Worker.CLEAR_CLEARED:
        return False
    proofs = proofs if proofs is not None else current_proofs(worker)
    needed = WorkflowRequirement.objects.filter(needed_to_clear=True, is_active=True).values_list("id", flat=True)
    _, missing = holds_on(worker, list(needed), on_day, proofs)
    return not missing


def refresh_cleared_until(worker):
    worker.cleared_until = cleared_until(worker)
    worker.save(update_fields=["cleared_until", "updated_at"])
    return worker.cleared_until


# --- Time: busy, time off, pay period ------------------------------------------


def busy_blocks(worker, starts_at, ends_at, exclude_shift_id=None):
    blocks = ScheduleBlock.objects.filter(worker=worker, starts_at__lt=ends_at, ends_at__gt=starts_at)
    if exclude_shift_id:
        blocks = blocks.exclude(shift_id=exclude_shift_id)
    return blocks


def on_time_off(worker, starts_at, ends_at):
    zone = tenant_timezone()
    first = timezone.localtime(starts_at, zone).date()
    last = timezone.localtime(ends_at, zone).date()
    return TimeOff.objects.filter(worker=worker, approved=True, starts_on__lte=last, ends_on__gte=first).exists()


def pay_period(on_day):
    """The pay period holding a day: periods of ``shift.pay_period_days`` from
    ``shift.pay_period_anchor``."""
    length = int(policy("shift.pay_period_days"))
    anchor = date.fromisoformat(str(policy("shift.pay_period_anchor")))
    offset = (on_day - anchor).days // length
    start = anchor + timedelta(days=offset * length)
    return start, start + timedelta(days=length - 1)


def hours_in_period(worker, on_day, exclude_shift_id=None):
    start, end = pay_period(on_day)
    zone = tenant_timezone()
    period_start = datetime.combine(start, datetime.min.time(), tzinfo=zone)
    period_end = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=zone)
    blocks = ScheduleBlock.objects.filter(worker=worker, starts_at__gte=period_start, starts_at__lt=period_end)
    if exclude_shift_id:
        blocks = blocks.exclude(shift_id=exclude_shift_id)
    return blocks.aggregate(total=Sum("hours"))["total"] or Decimal("0")


def booked_hours_in_week(worker, on_day):
    zone = tenant_timezone()
    monday = on_day - timedelta(days=on_day.weekday())
    start = datetime.combine(monday, datetime.min.time(), tzinfo=zone)
    return (
        ScheduleBlock.objects.filter(worker=worker, starts_at__gte=start, starts_at__lt=start + timedelta(days=7)).aggregate(
            total=Sum("hours")
        )["total"]
        or Decimal("0")
    )


# --- Sites a worker knows (WKR-27) -----------------------------------------------


def site_history(worker, now=None):
    """Shifts worked at each site and the last one, counted from shifts."""
    from apps.shifts.models import Shift

    now = now or timezone.now()
    worked = (
        Shift.objects.filter(filled_worker=worker, ends_at__lte=now)
        .exclude(status__in=[Shift.STATUS_CANCELLED, Shift.STATUS_NOT_FILLED])
        .values("site_id", "site__name", "starts_at")
    )
    history = {}
    for row in worked:
        entry = history.setdefault(row["site_id"], {"site_id": row["site_id"], "site": row["site__name"], "shifts": 0, "last": None})
        entry["shifts"] += 1
        if entry["last"] is None or row["starts_at"] > entry["last"]:
            entry["last"] = row["starts_at"]
    for known in SiteKnowledge.objects.filter(worker=worker).select_related("site"):
        entry = history.setdefault(known.site_id, {"site_id": known.site_id, "site": known.site.name, "shifts": 0, "last": None})
        entry["oriented_on"] = known.oriented_on
        entry["oriented_by"] = known.oriented_by_label
    return history


def shifts_at_site(worker, site_id, now=None):
    return site_history(worker, now).get(site_id, {"shifts": 0, "last": None})


# --- One person, whichever supplier (WKR-30) -------------------------------------


def _digits(value):
    return re.sub(r"\D", "", value or "")[-10:]


def _norm(value):
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def find_matches(first_name, last_name, date_of_birth, mobile):
    """Sure: name, date of birth and mobile all agree. Likely: two of them."""
    name = (_norm(first_name), _norm(last_name))
    phone = _digits(mobile)
    wide = Q(last_name__iexact=last_name.strip())
    if date_of_birth:
        wide |= Q(date_of_birth=date_of_birth)
    if phone:
        wide |= Q(mobile__icontains=phone[-7:])
    candidates = Worker.objects.filter(wide)
    sure, likely = [], []
    for worker in candidates:
        same_name = (_norm(worker.first_name), _norm(worker.last_name)) == name
        same_dob = bool(date_of_birth and worker.date_of_birth == date_of_birth)
        same_phone = bool(phone and _digits(worker.mobile) == phone)
        score = sum([same_name, same_dob, same_phone])
        if score == 3:
            sure.append(worker)
        elif score == 2:
            likely.append(worker)
    return sure, likely


def is_blocked(worker):
    return worker.clear_status == Worker.CLEAR_NOT_CLEARED
