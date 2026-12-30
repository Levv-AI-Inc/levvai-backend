"""Every move a shift makes, and who is told (SHF-*, LIFE-59 to LIFE-67).

In the owner team's hours nothing goes out by itself: a request waits until a
scheduler chooses (SHF-35). Outside them it goes straight to the site's usual
supplier (SHF-41). A decline or no answer always comes back to the team; Levv
never moves on to the next person by itself (SHF-48).
"""

import uuid
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import Membership
from apps.audit.services import record_activity
from apps.masterdata.models import SupplierCoverage
from apps.notifications.services import notify
from apps.people.services import display_name, get_team, supervisor_user_ids, team_is_open, team_user_ids
from apps.shifts import match
from apps.shifts.models import Shift, ShiftOffer, SiteProfile, SupplierRequest
from apps.tenancy.services import next_number, policy, tenant_timezone, term
from apps.workforce.models import ScheduleBlock, Worker

ROUTING_KEYS = {
    "assign_above_days": "routing.assign_above_days",
    "offer_one_minutes": "routing.offer_one_minutes",
    "offer_all_minutes": "routing.offer_all_minutes",
    "supplier_reminder_minutes": "routing.supplier_reminder_minutes",
    "owner_team": "routing.owner_team",
    "after_hours": "routing.after_hours",
}
REASONS = dict(Shift.REASON_CHOICES)


def filled_how(via):
    """How a shift was filled, in the tenant's words."""
    return {
        Shift.FILLED_ASSIGNED: "Assigned",
        Shift.FILLED_ACCEPTED: "Accepted an offer",
        Shift.FILLED_FROM_YES: "Said yes to the all-staff offer",
        Shift.FILLED_SUPPLIER: f"Offered by the {term('supplier').lower()}",
    }.get(via, "")


def request_status_label(status):
    return {
        SupplierRequest.STATUS_OPEN: "Waiting for a person",
        SupplierRequest.STATUS_FILLED: f"Filled by this {term('supplier').lower()}",
        SupplierRequest.STATUS_GONE: "Covered elsewhere",
        SupplierRequest.STATUS_WITHDRAWN: "Taken back",
    }.get(status, status)


class ShiftError(Exception):
    """A move the rules refuse, with the reason in plain words."""


# --- Words and people --------------------------------------------------------------


def local(value):
    return timezone.localtime(value, tenant_timezone())


def when_label(shift):
    start, end = local(shift.starts_at), local(shift.ends_at)
    return f"{start.strftime('%a %b')} {start.day}, {start.strftime('%H:%M')} to {end.strftime('%H:%M')}"


def owner_team(shift=None):
    key = (shift.routing.get("owner_team") if shift and shift.routing else None) or policy("routing.owner_team")
    return get_team(key)


def team_name():
    team = owner_team()
    return team.name if team else term("program_office")


def _name(user):
    return (f"{user.first_name} {user.last_name}".strip() or user.email) if user else "Levv"


def supplier_contact_ids(supplier_id):
    return list(
        Membership.objects.filter(
            tenant_id=connection.tenant.id,
            role=Membership.ROLE_SUPPLIER,
            supplier_id=supplier_id,
            status=Membership.STATUS_ACTIVE,
            is_active=True,
        ).values_list("user_id", flat=True)
    )


def _tell_worker(worker, *, title, body, record, event):
    notify(
        [worker.user_id] if worker.user_id else [],
        emails=[] if worker.user_id else [worker.email],
        title=title,
        body=body,
        link="/worker",
        record=record,
        event=event,
    )


def _tell_team(shift, *, title, body="", event):
    notify(team_user_ids(owner_team(shift)), title=title, body=body, link=f"/shifts/{shift.id}", record=shift, event=event)


def _need_text(shift):
    names = [n.name for n in shift.needs.all()]
    return ", ".join(names).lower() if names else ""


def _site_address(site):
    return ", ".join(part for part in [site.address_line1, site.city] if part)


def routing_snapshot():
    return {name: policy(key) for name, key in ROUTING_KEYS.items()}


def _routing(shift, name):
    value = (shift.routing or {}).get(name)
    return value if value is not None else policy(ROUTING_KEYS[name])


# --- Asking for a shift (SHF-10, SHF-17, LIFE-59) ----------------------------------


def usual_supplier(site, role, on_day):
    """SUPP-42. The supplier ranked first at the site whose agreement covers
    the role there; failing that, the first supplier that covers it."""
    ranked = SupplierCoverage.objects.filter(site=site, is_active=True, rank__isnull=False).order_by("rank")
    for coverage in ranked.select_related("supplier"):
        if match.line_for(coverage.supplier, role, site, on_day):
            return coverage.supplier
    from apps.masterdata.models import Supplier

    for supplier in Supplier.objects.filter(status=Supplier.STATUS_ACTIVE).order_by("name"):
        if match.line_for(supplier, role, site, on_day):
            return supplier
    return None


def where_it_goes(site, role, at=None):
    """The one line under Send on the request page."""
    at = at or timezone.now()
    team = owner_team()
    if team_is_open(team, at):
        return {"open": True, "text": f"Goes to the {team.name.lower() if team else 'team'}."}
    supplier = usual_supplier(site, role, local(at).date()) if role else None
    target = supplier.name if supplier else f"the usual {term('supplier').lower()}"
    closed = (team.name.split()[0] if team else "The team")
    return {"open": False, "text": f"{closed} is closed. Goes straight to {target}.", "supplier": supplier}


def _combine(day, hhmm):
    return datetime.combine(day, hhmm, tzinfo=tenant_timezone())


@transaction.atomic
def request_shifts(*, requester, site, role, day, start, end, count=1, reason="sick_call", note="", extra_need_ids=(),
                   named_worker=None, now=None):
    now = now or timezone.now()
    starts_at = _combine(day, start)
    ends_at = _combine(day, end)
    if ends_at <= starts_at:
        ends_at += timedelta(days=1)
    if starts_at <= now:
        raise ShiftError("The shift has to start in the future.")
    if count < 1 or count > 10:
        raise ShiftError("Ask for between 1 and 10 people.")
    hours = (Decimal((ends_at - starts_at).total_seconds()) / Decimal(3600)).quantize(Decimal("0.01"))
    profile = SiteProfile.objects.filter(site=site).first()
    need_ids = set(profile.needs.values_list("id", flat=True)) if profile else set()
    need_ids |= set(extra_need_ids or [])
    request_key = uuid.uuid4().hex[:12]
    routing = routing_snapshot()
    team = owner_team()
    open_now = team_is_open(team, now)

    shifts = []
    for _ in range(count):
        shift = Shift.objects.create(
            number=next_number("SH", year=local(now).year),
            request_key=request_key,
            site=site,
            cost_center=profile.cost_center if profile else None,
            role=role,
            starts_at=starts_at,
            ends_at=ends_at,
            hours=hours,
            named_worker=named_worker,
            reason=reason,
            note=note,
            requested_by_user_id=requester.id,
            requested_at=now,
            stage=Shift.STAGE_WITH_TEAM,
            stage_started_at=now,
            after_hours=not open_now,
            routing=routing,
        )
        shift.needs.set(need_ids)
        record_activity(shift, "requested", f"{_name(requester)} sent the request. Reason: {REASONS.get(reason, reason).lower()}.", actor=requester)
        needs = _need_text(shift)
        _tell_team(
            shift,
            title=f"New request: {site.name}, {when_label(shift)}",
            body=f"Needs {needs}." if needs else "",
            event="shift.requested",
        )
        record_activity(shift, "team_told", f"Levv told the {team.name.lower() if team else 'team'}.")
        if not open_now:
            supplier = usual_supplier(site, role, local(starts_at).date())
            if supplier:
                send_to_suppliers(shift, [supplier], by_user=None, now=now, after_hours=True)
        check_at_risk(shift, now)
        shifts.append(shift)
    return shifts


def mark_opened(shift, user):
    """The first time someone on the team opens a shift, it is on its activity."""
    from apps.audit.models import AuditEvent
    from apps.people.services import is_team_member

    if shift.status != Shift.STATUS_OPEN or not is_team_member(owner_team(shift), user):
        return
    with transaction.atomic():
        Shift.objects.select_for_update().filter(pk=shift.pk).first()
        already = AuditEvent.objects.filter(
            object_type=shift._meta.label_lower, object_id=str(shift.pk), action="opened", actor=user
        ).exists()
        if not already:
            record_activity(shift, "opened", f"{_name(user)} opened it.", actor=user)


def _require_open(shift):
    if shift.status != Shift.STATUS_OPEN:
        raise ShiftError("This shift has been covered." if shift.status == Shift.STATUS_FILLED else "This shift is no longer open.")


def _acted(shift, now):
    if not shift.team_acted_at:
        shift.team_acted_at = now


def button_for(shift, now=None):
    """SHF-13. Assign when the shift is far away, Ask when it is close."""
    now = now or timezone.now()
    days = (local(shift.starts_at).date() - local(now).date()).days
    return "assign" if days > int(_routing(shift, "assign_above_days")) else "ask"


# --- Own staff: Assign, Ask, Offer to all (SHF-13, SHF-37, SHF-38) ------------------


def _withdraw_pending(shift, by_user, now):
    pending = list(shift.offers.filter(answer=ShiftOffer.ANSWER_PENDING).select_related("worker"))
    for offer in pending:
        offer.answer = ShiftOffer.ANSWER_WITHDRAWN
        offer.answered_at = now
        offer.save(update_fields=["answer", "answered_at"])
        _tell_worker(
            offer.worker,
            title=f"Offer taken back: {shift.site.name}, {when_label(shift)}",
            body=f"The {team_name().lower()} took this offer back. You do not need to answer.",
            record=shift,
            event="offer.withdrawn",
        )
    return pending


def _withdraw_requests(shift, now, *, status=SupplierRequest.STATUS_WITHDRAWN, keep=None):
    for request in shift.supplier_requests.filter(status=SupplierRequest.STATUS_OPEN).select_related("supplier"):
        if keep and request.pk == keep.pk:
            continue
        request.status = status
        request.save(update_fields=["status"])
        notify(
            supplier_contact_ids(request.supplier_id),
            title=(f"Shift covered: {shift.site.name}, {when_label(shift)}" if status == SupplierRequest.STATUS_GONE
                   else f"Shift taken back: {shift.site.name}, {when_label(shift)}"),
            body="You do not need to offer anyone for this shift.",
            link="/supplier/shifts",
            record=shift,
            event="supplier_request.closed",
        )


def _eligible(shift, worker, now):
    candidate = match.check_worker(worker, shift, now=now)
    if not candidate.can:
        raise ShiftError(f"{worker.full_name} cannot take this shift: {'; '.join(candidate.reasons)}.")
    return candidate


@transaction.atomic
def ask(shift, worker, by_user, now=None):
    now = now or timezone.now()
    _require_open(shift)
    if not worker.is_own_staff:
        raise ShiftError(f"{worker.full_name} works for a {term('supplier').lower()}: send the shift to them instead.")
    candidate = _eligible(shift, worker, now)
    _withdraw_pending(shift, by_user, now)
    _withdraw_requests(shift, now)
    minutes = int(_routing(shift, "offer_one_minutes"))
    deadline = now + timedelta(minutes=minutes)
    ShiftOffer.objects.create(
        shift=shift,
        worker=worker,
        kind=ShiftOffer.KIND_ONE,
        sent_by_user_id=by_user.id,
        sent_at=now,
        answer_by=deadline,
        hours_after=candidate.hours_after,
    )
    shift.stage = Shift.STAGE_ASKED_ONE
    shift.stage_started_at = now
    shift.stage_deadline = deadline
    shift.stage_note = f"{worker.full_name}, {worker.worker_type.name.lower()}. Asked by {_name(by_user)} at {local(now).strftime('%H:%M')}."
    _acted(shift, now)
    shift.save()
    _tell_worker(
        worker,
        title=f"Can you take a shift? {shift.site.name}, {when_label(shift)}",
        body=f"{_site_address(shift.site)}. Accept or decline in the worker portal by {local(deadline).strftime('%H:%M')}.",
        record=shift,
        event="offer.sent",
    )
    record_activity(shift, "asked", f"{_name(by_user)} asked {worker.full_name}. {minutes} minutes to answer.", actor=by_user)
    return shift


@transaction.atomic
def assign(shift, worker, by_user, now=None):
    """SHF-13 Assign, and SHF-40 assigning by hand."""
    now = now or timezone.now()
    _require_open(shift)
    if not worker.is_own_staff:
        raise ShiftError(f"{worker.full_name} works for a {term('supplier').lower()}: the {term('supplier').lower()} offers them.")
    _eligible(shift, worker, now)
    _withdraw_pending(shift, by_user, now)
    _withdraw_requests(shift, now)
    _acted(shift, now)
    fill(shift, worker, Shift.FILLED_ASSIGNED, by_user=by_user, now=now)
    record_activity(shift, "assigned", f"{_name(by_user)} assigned {worker.full_name}.", actor=by_user)
    return shift


def offer_all_targets(shift, now=None):
    """Everyone in the lists after the first who can take it (SHF-38)."""
    lists = match.staff_lists(shift, now=now)
    return [c for group in lists[1:] for c in group["able"] if c.declined_at is None]


@transaction.atomic
def offer_all(shift, by_user, now=None):
    now = now or timezone.now()
    _require_open(shift)
    targets = offer_all_targets(shift, now)
    if not targets:
        raise ShiftError("Nobody else on staff can take this shift.")
    _withdraw_pending(shift, by_user, now)
    _withdraw_requests(shift, now)
    minutes = int(_routing(shift, "offer_all_minutes"))
    deadline = now + timedelta(minutes=minutes)
    for candidate in targets:
        ShiftOffer.objects.create(
            shift=shift,
            worker=candidate.worker,
            kind=ShiftOffer.KIND_ALL,
            sent_by_user_id=by_user.id,
            sent_at=now,
            answer_by=deadline,
            hours_after=candidate.hours_after,
        )
        _tell_worker(
            candidate.worker,
            title=f"Shift open to all staff: {shift.site.name}, {when_label(shift)}",
            body=f"{_site_address(shift.site)}. Say if you can take it by {local(deadline).strftime('%H:%M')}. The {team_name().lower()} picks from those who say yes.",
            record=shift,
            event="offer.sent_all",
        )
    shift.stage = Shift.STAGE_OFFERED_ALL
    shift.stage_started_at = now
    shift.stage_deadline = deadline
    shift.stage_note = f"Offer to all {len(targets)}."
    _acted(shift, now)
    shift.save()
    record_activity(shift, "offered_all", f"{_name(by_user)} offered it to all {len(targets)}. {minutes} minutes to answer.", actor=by_user)
    return shift


def back_with_team(shift, note, now, *, event="shift.back"):
    """SHF-48, LIFE-67."""
    shift.stage = Shift.STAGE_BACK_WITH_TEAM
    shift.stage_started_at = now
    shift.stage_deadline = None
    shift.stage_note = note
    shift.save()
    _tell_team(shift, title=f"Back with you: {shift.site.name}, {when_label(shift)}", body=note, event=event)
    record_activity(shift, "back_with_team", f"Back with the {team_name().lower()}: {note}")


@transaction.atomic
def answer_offer(offer, accept, *, by_phone=False, by_user=None, now=None):
    """SHF-37, SHF-38, SHF-45. Returns what the worker is shown."""
    now = now or timezone.now()
    shift = offer.shift
    if offer.answer not in (ShiftOffer.ANSWER_PENDING,) or shift.status != Shift.STATUS_OPEN:
        return {"result": "gone", "message": "This shift has been covered."}
    if offer.answer_by <= now:
        return {"result": "gone", "message": "The time to answer has passed."}
    worker = offer.worker
    offer.answered_at = now
    offer.answered_by_phone = by_phone
    actor = by_user
    via_phone = f" by phone, recorded by {_name(by_user)}" if by_phone else ""

    if offer.kind == ShiftOffer.KIND_ONE:
        if accept:
            offer.answer = ShiftOffer.ANSWER_ACCEPTED
            offer.save()
            fill(shift, worker, Shift.FILLED_ACCEPTED, by_label=worker.full_name, now=now)
            record_activity(shift, "accepted", f"{worker.full_name} accepted{via_phone}. Filled.", actor=actor, actor_label="" if actor else worker.full_name)
            return {"result": "booked", "message": "You are booked.", "ask_for": _ask_for(shift)}
        offer.answer = ShiftOffer.ANSWER_DECLINED
        offer.save()
        record_activity(shift, "declined", f"{worker.full_name} declined{via_phone}.", actor=actor, actor_label="" if actor else worker.full_name)
        back_with_team(shift, f"{worker.full_name} declined at {local(now).strftime('%H:%M')}.", now, event="offer.declined")
        return {"result": "declined", "message": f"Thank you. The {team_name().lower()} has been told."}

    if accept:
        first_yes = not shift.offers.filter(kind=ShiftOffer.KIND_ALL, answer=ShiftOffer.ANSWER_ACCEPTED).exists()
        offer.answer = ShiftOffer.ANSWER_ACCEPTED
        offer.save()
        hours = f" {offer.hours_after.normalize():f} hours after this shift." if offer.hours_after is not None else ""
        record_activity(shift, "said_yes", f"{worker.full_name} said yes{via_phone}.{hours}", actor=actor, actor_label="" if actor else worker.full_name)
        if first_yes:
            _tell_team(
                shift,
                title=f"First yes: {shift.site.name}, {when_label(shift)}",
                body=f"{worker.full_name} can take it. Open the shift to pick.",
                event="offer.first_yes",
            )
        return {
            "result": "said_yes",
            "message": f"You are not booked yet. The {team_name().lower()} will pick, and tell you by {local(offer.answer_by).strftime('%H:%M')}.",
        }
    offer.answer = ShiftOffer.ANSWER_DECLINED
    offer.save()
    record_activity(shift, "declined", f"{worker.full_name} said no{via_phone}.", actor=actor, actor_label="" if actor else worker.full_name)
    live = shift.offers.filter(kind=ShiftOffer.KIND_ALL, answer__in=[ShiftOffer.ANSWER_PENDING, ShiftOffer.ANSWER_ACCEPTED])
    if not live.exists():
        back_with_team(shift, "Everyone said no to the offer to all.", now, event="offer.all_declined")
    return {"result": "declined", "message": f"Thank you. The {team_name().lower()} has been told."}


@transaction.atomic
def assign_from_yes(shift, offer, by_user, now=None):
    now = now or timezone.now()
    _require_open(shift)
    if offer.shift_id != shift.id or offer.kind != ShiftOffer.KIND_ALL or offer.answer != ShiftOffer.ANSWER_ACCEPTED:
        raise ShiftError("Pick someone who said yes.")
    _eligible(shift, offer.worker, now)
    fill(shift, offer.worker, Shift.FILLED_FROM_YES, by_user=by_user, now=now)
    record_activity(shift, "assigned", f"{_name(by_user)} assigned {offer.worker.full_name}, who said yes.", actor=by_user)
    return shift


@transaction.atomic
def take_back(shift, by_user, now=None):
    """SHF-40. Take the shift back from a worker, all staff or a supplier."""
    now = now or timezone.now()
    _require_open(shift)
    _withdraw_pending(shift, by_user, now)
    _withdraw_requests(shift, now)
    shift.stage = Shift.STAGE_WITH_TEAM
    shift.stage_started_at = now
    shift.stage_deadline = None
    shift.stage_note = f"Taken back by {_name(by_user)}."
    _acted(shift, now)
    shift.save()
    record_activity(shift, "taken_back", f"{_name(by_user)} took it back.", actor=by_user)
    return shift


# --- Suppliers (SHF-15 to SHF-22, SHF-41, SHF-50) ------------------------------------


@transaction.atomic
def send_to_suppliers(shift, suppliers, *, by_user, asked_for=None, now=None, after_hours=False):
    now = now or timezone.now()
    _require_open(shift)
    day = local(shift.starts_at).date()
    lines = {}
    for supplier in suppliers:
        line = match.line_for(supplier, shift.role, shift.site, day)
        if line is None:
            raise ShiftError(f"{supplier.name} has no agreement for {shift.role.name} at {shift.site.name}.")
        lines[supplier.id] = line
    if by_user is not None:
        _withdraw_pending(shift, by_user, now)
    minutes = int(_routing(shift, "supplier_reminder_minutes"))
    sent = []
    for supplier in suppliers:
        if shift.supplier_requests.filter(supplier=supplier, status=SupplierRequest.STATUS_OPEN).exists():
            continue
        request = SupplierRequest.objects.create(
            shift=shift,
            supplier=supplier,
            sent_by_user_id=by_user.id if by_user else None,
            sent_at=now,
            remind_at=now + timedelta(minutes=minutes),
            asked_for=asked_for,
        )
        sent.append(request)
        line = lines[supplier.id]
        rate = f" Agreed rate: {shift_currency(line)}{line.bill_rate:.2f} an hour." if line.bill_rate is not None else ""
        needs = _need_text(shift)
        asked = f" Asked for: {asked_for.short_name}." if asked_for else ""
        notify(
            supplier_contact_ids(supplier.id),
            title=f"Shift to fill: {shift.role.name}, {shift.site.name}, {when_label(shift)}",
            body=f"{_site_address(shift.site)}.{' Needs ' + needs + '.' if needs else ''}{rate}{asked}",
            link=f"/supplier/shifts/{shift.id}",
            record=shift,
            event="supplier_request.sent",
        )
    names = ", ".join(r.supplier.name for r in sent) or ", ".join(s.name for s in suppliers)
    shift.stage = Shift.STAGE_WITH_SUPPLIER
    shift.stage_started_at = now
    shift.stage_deadline = now + timedelta(minutes=minutes)
    if after_hours:
        shift.stage_note = f"{names}. Sent by Levv at {local(now).strftime('%H:%M')}: the {team_name().lower()} was closed."
        record_activity(shift, "sent_to_supplier", f"The {team_name().lower()} was closed. Levv sent it to {names}, the usual {term('supplier').lower()} for {shift.site.name}.")
    else:
        shift.stage_note = f"{names}. Sent by {_name(by_user)} at {local(now).strftime('%H:%M')}."
        _acted(shift, now)
        record_activity(shift, "sent_to_supplier", f"{_name(by_user)} sent it to {names}.", actor=by_user)
    shift.save()
    return sent


def shift_currency(line):
    return "CA$" if line.agreement.currency == "CAD" else f"{line.agreement.currency} "


@transaction.atomic
def supplier_offer(shift, supplier_id, worker, by_user, now=None):
    """SHF-20, SHF-21, SHF-22. The first valid offer fills the shift."""
    now = now or timezone.now()
    request = shift.supplier_requests.filter(supplier_id=supplier_id, status=SupplierRequest.STATUS_OPEN).first()
    if shift.status != Shift.STATUS_OPEN:
        raise ShiftError("This shift has been covered.")
    if request is None:
        raise ShiftError("This shift is not with you.")
    if not match.supplier_workers(request.supplier).filter(pk=worker.pk).exists():
        raise ShiftError("This person is not one of your people.")
    checks = match.offer_checks(worker, shift, now=now)
    request.checks = checks
    request.offered_worker = worker
    request.offered_by_label = _name(by_user)
    request.offered_at = now
    passed = all(check["passed"] for check in checks)
    if passed:
        request.status = SupplierRequest.STATUS_FILLED
        request.save()
        fill(shift, worker, Shift.FILLED_SUPPLIER, by_label=f"{_name(by_user)}, {request.supplier.name}", supplier_request=request, now=now)
        record_activity(
            shift,
            "supplier_offer",
            f"{_name(by_user)} ({request.supplier.name}) offered {worker.full_name}. Levv checked: cleared, holds what the shift needs, not booked, not blocked. Filled.",
            actor=by_user,
        )
    else:
        request.save()
        failed = "; ".join(check["label"].lower() for check in checks if not check["passed"])
        record_activity(shift, "supplier_offer_failed", f"{_name(by_user)} ({request.supplier.name}) offered {worker.full_name}. Not filled: {failed}.", actor=by_user)
    return {"filled": passed, "checks": checks}


# --- Filling (LIFE-60, SHF-39, SHF-49) -----------------------------------------------


def _ask_for(shift):
    profile = SiteProfile.objects.filter(site=shift.site).first()
    return profile.ask_for if profile else ""


def fill(shift, worker, via, *, by_user=None, by_label="", supplier_request=None, now=None):
    now = now or timezone.now()
    shift.status = Shift.STATUS_FILLED
    shift.stage = Shift.STAGE_DONE
    shift.stage_deadline = None
    shift.filled_worker = worker
    shift.filled_via = via
    shift.filled_at = now
    shift.filled_by_label = by_label or _name(by_user)
    if not worker.is_own_staff:
        supplier = supplier_request.supplier if supplier_request else worker.supplier
        line = match.line_for(supplier, shift.role, shift.site, local(shift.starts_at).date())
        shift.supplier = supplier
        shift.agreement_line = line
        shift.rate = line.bill_rate if line else None
        shift.cost = (shift.rate * shift.hours).quantize(Decimal("0.01"), ROUND_HALF_UP) if shift.rate is not None else None
    # STAGED: INT-23. The filled shift is marked as sent to the time system;
    # nothing is sent until the connection exists.
    shift.time_system_sent_at = now
    shift.save()

    ScheduleBlock.objects.filter(shift_id=shift.id).delete()
    ScheduleBlock.objects.create(
        worker=worker,
        starts_at=shift.starts_at,
        ends_at=shift.ends_at,
        hours=shift.hours,
        site=shift.site,
        source=ScheduleBlock.SOURCE_LEVV,
        shift_id=shift.id,
    )

    # Everyone else who was asked, or said yes, is told it is gone.
    for offer in shift.offers.filter(answer__in=[ShiftOffer.ANSWER_PENDING, ShiftOffer.ANSWER_ACCEPTED]).exclude(worker=worker).select_related("worker"):
        offer.answer = ShiftOffer.ANSWER_GONE
        offer.answered_at = offer.answered_at or now
        offer.save(update_fields=["answer", "answered_at"])
        _tell_worker(offer.worker, title=f"Shift covered: {shift.site.name}, {when_label(shift)}", body="This shift has been covered. Thank you.", record=shift, event="offer.gone")
    _withdraw_requests(shift, now, status=SupplierRequest.STATUS_GONE, keep=supplier_request)

    ask_for = _ask_for(shift)
    _tell_worker(
        worker,
        title=f"You are booked: {shift.site.name}, {when_label(shift)}",
        body=f"{_site_address(shift.site)}.{' Ask for ' + ask_for + '.' if ask_for else ''}",
        record=shift,
        event="shift.filled.worker",
    )
    came = f"from {shift.supplier.name}" if shift.supplier_id else "own staff"
    how = filled_how(via).lower()
    _tell_team(shift, title=f"Filled: {shift.site.name}, {when_label(shift)}", body=f"{worker.full_name} ({worker.worker_type.name}, {came}). {how.capitalize()}.", event="shift.filled.team")
    if shift.requested_by_user_id:
        notify(
            [shift.requested_by_user_id],
            title=f"{worker.full_name} is coming: {shift.site.name}, {when_label(shift)}",
            body=f"{worker.full_name}{' from ' + shift.supplier.name if shift.supplier_id else ''} is coming.",
            link=f"/shifts/{shift.id}",
            record=shift,
            event="shift.filled.requester",
        )
    record_activity(shift, "time_system", "Levv marked it as sent to the time system (staged: nothing is sent yet).")
    return shift


def _unfill(shift, now):
    ScheduleBlock.objects.filter(shift_id=shift.id).delete()
    shift.status = Shift.STATUS_OPEN
    shift.filled_worker = None
    shift.filled_via = ""
    shift.filled_at = None
    shift.filled_by_label = ""
    shift.supplier = None
    shift.agreement_line = None
    shift.rate = None
    shift.cost = None
    shift.time_system_sent_at = None


# --- Change, cancel, drop out (SHF-16, SHF-23, SHF-24, LIFE-61, LIFE-65) --------------


@transaction.atomic
def cancel(shift, by_user, reason, now=None):
    now = now or timezone.now()
    if shift.status not in (Shift.STATUS_OPEN, Shift.STATUS_FILLED):
        raise ShiftError("Only an open or filled shift can be cancelled.")
    if not reason:
        raise ShiftError("Give a reason for the cancel.")
    worker = shift.filled_worker
    supplier_id = shift.supplier_id
    _withdraw_pending(shift, by_user, now)
    _withdraw_requests(shift, now)
    ScheduleBlock.objects.filter(shift_id=shift.id).delete()
    shift.status = Shift.STATUS_CANCELLED
    shift.stage = Shift.STAGE_DONE
    shift.stage_deadline = None
    shift.cancelled_reason = reason
    shift.cancelled_at = now
    shift.save()
    if worker:
        _tell_worker(worker, title=f"Shift cancelled: {shift.site.name}, {when_label(shift)}", body=f"Reason: {reason}", record=shift, event="shift.cancelled.worker")
    if supplier_id:
        notify(supplier_contact_ids(supplier_id), title=f"Shift cancelled: {shift.site.name}, {when_label(shift)}", body=f"Reason: {reason}", link="/supplier/shifts/mine", record=shift, event="shift.cancelled.supplier")
    hours_before = (shift.starts_at - now).total_seconds() / 3600
    record_activity(
        shift,
        "cancelled",
        f"{_name(by_user)} cancelled it, {hours_before:.1f} hours before the start. Reason: {reason}",
        actor=by_user,
        changes={"hours_before_start": round(hours_before, 1)},
    )
    return shift


@transaction.atomic
def supplier_drop(shift, supplier_id, by_user, reason, now=None, *, did_not_arrive=False):
    """SHF-24, LIFE-61. The supplier takes its person off, or the person does
    not arrive: the shift is Open again at once and goes back out. Both are
    counted against the supplier."""
    now = now or timezone.now()
    if shift.status != Shift.STATUS_FILLED or shift.supplier_id != supplier_id:
        raise ShiftError("This shift is not filled by that supplier.")
    worker = shift.filled_worker
    supplier = shift.supplier
    filled_request = shift.supplier_requests.filter(supplier_id=supplier_id, status=SupplierRequest.STATUS_FILLED).first()
    if filled_request:
        filled_request.status = SupplierRequest.STATUS_WITHDRAWN
        filled_request.dropped_at = now
        filled_request.save(update_fields=["status", "dropped_at"])
    asked_before = list(
        {r.supplier for r in shift.supplier_requests.select_related("supplier")}
    )
    _unfill(shift, now)
    shift.save()
    what = "did not arrive" if did_not_arrive else "was taken off"
    record_activity(shift, "dropped", f"{worker.full_name} {what} ({supplier.name}). Reason: {reason}", actor=by_user, changes={"supplier_id": supplier_id})
    if worker:
        _tell_worker(worker, title=f"Off the shift: {shift.site.name}, {when_label(shift)}", body="You are no longer booked for this shift.", record=shift, event="shift.dropped.worker")
    if shift.ends_at > now:
        send_to_suppliers(shift, asked_before or [supplier], by_user=None, now=now)
        shift.stage_note = f"Back out: {worker.full_name} {what}. Sent again to {', '.join(s.name for s in asked_before or [supplier])}."
        shift.save(update_fields=["stage_note"])
    _tell_team(shift, title=f"Open again: {shift.site.name}, {when_label(shift)}", body=f"{worker.full_name} {what} ({supplier.name}).", event="shift.reopened")
    return shift


@transaction.atomic
def worker_cannot_make_it(shift, worker, reason, now=None):
    """SHF-23. A supplier's worker tells the supplier; own staff tell the team."""
    now = now or timezone.now()
    if shift.status != Shift.STATUS_FILLED or shift.filled_worker_id != worker.id:
        raise ShiftError("You are not booked on this shift.")
    record_activity(shift, "cannot_make_it", f"{worker.full_name} said they cannot make it. Reason: {reason}", actor_label=worker.full_name)
    if worker.is_own_staff:
        _unfill(shift, now)
        shift.save()
        back_with_team(shift, f"{worker.full_name} cannot make it.", now, event="shift.cannot_make_it")
        return {"message": f"The {team_name().lower()} has been told."}
    notify(
        supplier_contact_ids(shift.supplier_id),
        title=f"{worker.full_name} cannot make it: {shift.site.name}, {when_label(shift)}",
        body=f"Reason: {reason}. Offer someone else or give the shift back.",
        link="/supplier/shifts/mine",
        record=shift,
        event="shift.cannot_make_it.supplier",
    )
    return {"message": f"{shift.supplier.name} has been told."}


# --- What Levv does by itself (LIFE-62, LIFE-63) -----------------------------------


def check_at_risk(shift, now=None):
    now = now or timezone.now()
    if shift.status != Shift.STATUS_OPEN or shift.at_risk_notified_at:
        return False
    hours = Decimal(str(policy("shift.at_risk_hours")))
    if shift.starts_at - now <= timedelta(hours=float(hours)):
        shift.at_risk_notified_at = now
        shift.save(update_fields=["at_risk_notified_at"])
        record_activity(shift, "at_risk", f"Levv marked it At risk: it starts within {hours.normalize():f} hours.")
        _tell_team(shift, title=f"At risk: {shift.site.name}, {when_label(shift)}", body="Still open and starting soon.", event="shift.at_risk")
        return True
    return False


def is_at_risk(shift, now=None):
    now = now or timezone.now()
    hours = float(policy("shift.at_risk_hours"))
    return shift.status == Shift.STATUS_OPEN and shift.starts_at - now <= timedelta(hours=hours) and shift.starts_at > now


def mark_not_filled(shift, now):
    _withdraw_pending(shift, None, now)
    _withdraw_requests(shift, now)
    shift.status = Shift.STATUS_NOT_FILLED
    shift.stage = Shift.STAGE_DONE
    shift.stage_deadline = None
    shift.save()
    record_activity(shift, "not_filled", "The start time passed with nobody on it. Not filled.")
    users = team_user_ids(owner_team(shift)) + ([shift.requested_by_user_id] if shift.requested_by_user_id else [])
    notify(users, title=f"Not filled: {shift.site.name}, {when_label(shift)}", link=f"/shifts/{shift.id}", record=shift, event="shift.not_filled")


def requester_label(shift):
    return display_name(shift.requested_by_user_id)


def supervisors_for(shift):
    return supervisor_user_ids(shift.site_id, connection.tenant.id)
