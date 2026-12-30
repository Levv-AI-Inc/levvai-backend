"""What each person is sent about a shift. Redaction happens here, on the
server (rule 9): a supervisor never gets hours, overtime, rates, cost or who
said no; a supplier never gets the cost centre, the requester's note or
anything about another supplier; a worker gets only their own.
"""

from datetime import timedelta

from django.utils import timezone

from apps.audit.services import activity_for, serialize_activity
from apps.people.services import display_name
from apps.shifts import match, services
from apps.shifts.models import Shift, ShiftOffer, SiteProfile, SupplierRequest
from apps.tenancy.services import local_now, policy, term


# Activity lines that name who was asked and what they answered. Only people
# who may see answers get them (a program supervisor does not).
ANSWER_ACTIONS = {"asked", "declined", "expired", "said_yes", "back_with_team", "supplier_offer_failed"}


def visible_activity(record, viewer):
    return [
        serialize_activity(event)
        for event in activity_for(record)
        if viewer.sees("answers") or event.action not in ANSWER_ACTIONS
    ]


def _num(value):
    return float(value) if value is not None else None


def _minutes_until(value, now):
    return int((value - now).total_seconds() // 60) if value else None


def _in_words(minutes):
    if minutes is None:
        return ""
    if minutes < 0:
        return "started"
    days, rest = divmod(minutes, 60 * 24)
    hours, mins = divmod(rest, 60)
    if days >= 2:
        return f"{days} days"
    if days == 1:
        return f"{24 + hours} h"
    return f"{hours} h {mins:02d} min" if hours else f"{mins} min"


def day_label(shift, now):
    start = services.local(shift.starts_at).date()
    today = local_now(now).date()
    if start == today:
        return "Today"
    if start == today + timedelta(days=1):
        return "Tomorrow"
    return f"{services.local(shift.starts_at).strftime('%a, %b')} {start.day}"


def time_label(shift):
    return f"{services.local(shift.starts_at).strftime('%H:%M')} to {services.local(shift.ends_at).strftime('%H:%M')}"


def _site(site):
    return {"id": site.id, "name": site.name, "code": site.code, "address": services._site_address(site)}


def _who_is_coming(shift, viewer):
    worker = shift.filled_worker
    if not worker:
        return None
    return {
        "id": worker.id,
        "name": worker.full_name,
        "short_name": worker.short_name,
        "type": worker.worker_type.name,
        "works_for": shift.supplier.name if shift.supplier_id else None,
        "own_staff": worker.is_own_staff,
        "how": services.filled_how(shift.filled_via),
        "filled_at": shift.filled_at,
        "filled_by": shift.filled_by_label if viewer.sees("answers") else None,
    }


def stand(shift, viewer, now):
    """SHF-42. Who has it now, in words, and the time left on this step."""
    team = services.team_name()
    answers = viewer.sees("answers")
    deadline_minutes = _minutes_until(shift.stage_deadline, now)
    if shift.status == Shift.STATUS_FILLED:
        coming = shift.filled_worker.full_name if shift.filled_worker else ""
        return {"key": "filled", "label": "Filled", "tone": "emerald", "text": f"{coming} is coming." if coming else "", "time_left": None}
    if shift.status != Shift.STATUS_OPEN:
        return {"key": shift.status, "label": shift.get_status_display(), "tone": "slate", "text": shift.cancelled_reason, "time_left": None}

    requester = display_name(shift.requested_by_user_id)
    sent_at = services.local(shift.requested_at).strftime("%H:%M")
    if shift.stage == Shift.STAGE_WITH_TEAM:
        if not shift.team_acted_at:
            return {"key": "new", "label": "New", "tone": "blue", "text": f"Nobody asked yet. Sent by {requester} at {sent_at}.", "time_left": None}
        return {"key": "with_team", "label": f"With the {team.lower()}", "tone": "blue", "text": shift.stage_note if answers else "", "time_left": None}
    if shift.stage == Shift.STAGE_ASKED_ONE:
        text = shift.stage_note if answers else "A worker has been asked."
        return {"key": "asked", "label": "Asked", "tone": "blue", "text": text, "time_left": deadline_minutes}
    if shift.stage == Shift.STAGE_OFFERED_ALL:
        yes = shift.offers.filter(kind=ShiftOffer.KIND_ALL, answer=ShiftOffer.ANSWER_ACCEPTED).count()
        asked = shift.offers.filter(kind=ShiftOffer.KIND_ALL).count()
        text = f"Offer to all {asked}, {yes} said yes." if answers else "Offered to all staff who fit."
        return {"key": "offered_all", "label": "Offer to all", "tone": "blue", "text": text, "time_left": deadline_minutes, "yes": yes if answers else None}
    if shift.stage == Shift.STAGE_WITH_SUPPLIER:
        requests = list(shift.supplier_requests.filter(status=SupplierRequest.STATUS_OPEN).select_related("supplier"))
        reminded = any(r.reminded_at for r in requests)
        names = ", ".join(r.supplier.name for r in requests)
        first = min((r.sent_at for r in requests), default=None)
        ago = int((now - first).total_seconds() // 60) if first else 0
        text = shift.stage_note or f"{names}, asked {ago} minutes ago."
        if reminded:
            text = f"{names}, asked {ago} minutes ago. Reminded."
        return {"key": "with_supplier", "label": f"With an {term('supplier').split()[0].lower()}", "tone": "violet", "text": text, "time_left": None, "reminded": reminded}
    if shift.stage == Shift.STAGE_BACK_WITH_TEAM:
        text = shift.stage_note if answers else f"Back with the {team.lower()}."
        return {"key": "back", "label": "Back with you", "tone": "rose", "text": text, "time_left": None}
    return {"key": shift.stage, "label": shift.get_stage_display(), "tone": "slate", "text": "", "time_left": None}


def flags(shift, viewer, now):
    out = []
    if services.is_at_risk(shift, now):
        out.append({"key": "at_risk", "label": "At risk"})
    if shift.after_hours:
        out.append({"key": "after_hours", "label": "After hours"})
    if shift.status == Shift.STATUS_FILLED and shift.ends_at <= now and shift.approved_hours is None:
        out.append({"key": "to_confirm", "label": "To confirm"})
    if viewer.sees("hours") and difference_flag(shift):
        out.append({"key": "time_difference", "label": "Hours differ"})
    return out


def difference_flag(shift):
    """SHF-29. Real times that differ from the plan by more than the set minutes."""
    if not (shift.actual_start and shift.actual_end):
        return False
    limit = timedelta(minutes=int(policy("shift.time_difference_minutes")))
    return abs(shift.actual_start - shift.starts_at) > limit or abs(shift.actual_end - shift.ends_at) > limit


def next_action(shift, stand_info):
    if shift.status != Shift.STATUS_OPEN:
        return None
    if stand_info["key"] == "offered_all" and stand_info.get("yes"):
        return "see_answers"
    if stand_info["key"] == "with_supplier" and stand_info.get("reminded"):
        return "remind_supplier"
    return "open"


def shift_summary(shift, viewer, now):
    stand_info = stand(shift, viewer, now)
    data = {
        "id": shift.id,
        "number": shift.number,
        "site": _site(shift.site),
        "role": {"id": shift.role_id, "name": shift.role.name},
        "starts_at": shift.starts_at,
        "ends_at": shift.ends_at,
        "hours": _num(shift.hours),
        "day_label": day_label(shift, now),
        "time_label": time_label(shift),
        "starts_in": _in_words(_minutes_until(shift.starts_at, now)),
        "needs": [r.name for r in shift.needs.all()],
        "status": shift.status,
        "status_label": shift.get_status_display(),
        "stand": stand_info,
        "flags": flags(shift, viewer, now),
        "who_is_coming": _who_is_coming(shift, viewer),
        "requested_by": display_name(shift.requested_by_user_id),
        "requested_at": shift.requested_at,
        "next_action": next_action(shift, stand_info),
    }
    if shift.filled_worker and shift.supplier_id:
        request = shift.supplier_requests.filter(supplier_id=shift.supplier_id).order_by("sent_at").first()
        if request:
            asked = services.local(request.sent_at).strftime("%-I:%M %p").lower()
            filled = services.local(shift.filled_at).strftime("%-I:%M %p").lower()
            data["came_through"] = f"Asked at {asked}. Filled at {filled}."
    return data


def _candidate(c, viewer, *, supplier_view=False):
    data = {
        "worker_id": c.worker.id,
        "name": c.worker.full_name,
        "type": c.worker.worker_type.name,
        "named": c.named,
        "reasons": c.reasons,
        "site_shifts": c.site_shifts,
        "site_last": c.site_last,
        "oriented_on": c.oriented_on,
        "declined_at": c.declined_at if viewer.sees("answers") else None,
        "nova": c.nova,
    }
    if supplier_view:
        data["cleared_until"] = c.cleared_until
        data["week_hours"] = _num(c.week_hours)
    if viewer.sees("hours") and not supplier_view:
        data.update(
            {
                "hours_now": _num(c.hours_now),
                "hours_after": _num(c.hours_after),
                "contracted": _num(c.contracted),
                "over_overtime": c.over_overtime,
                "over_contracted": c.over_contracted,
            }
        )
    return data


def who_can_take(shift, viewer, now):
    lists = match.staff_lists(shift, now=now)
    suppliers = match.supplier_list(shift, now=now)
    offer_all = services.offer_all_targets(shift, now)
    return {
        "button": services.button_for(shift, now),
        "assign_above_days": services._routing(shift, "assign_above_days"),
        "lists": [
            {
                "number": group["number"],
                "label": group["label"],
                "able": [_candidate(c, viewer) for c in group["able"]],
                "unable": [_candidate(c, viewer) for c in group["unable"]],
            }
            for group in lists
        ],
        "offer_all_count": len(offer_all),
        "suppliers": [
            {
                "id": row["supplier"].id,
                "name": row["supplier"].name,
                "rank": row["rank"],
                "usual": row["rank"] == 1,
                "rate": _num(row["line"].bill_rate) if viewer.sees("rates") else None,
                "able": row["able"],
                "know_site": row["know_site"],
                "top": {"name": row["top"].worker.full_name, "shifts": row["top"].site_shifts} if row["top"] else None,
                "nova": row.get("nova", ""),
                "open_request": shift.supplier_requests.filter(supplier=row["supplier"], status=SupplierRequest.STATUS_OPEN).exists(),
            }
            for row in suppliers
        ],
    }


def shift_detail(shift, viewer, now):
    data = shift_summary(shift, viewer, now)
    profile = SiteProfile.objects.filter(site=shift.site).first()
    data.update(
        {
            "reason": dict(Shift.REASON_CHOICES).get(shift.reason, shift.reason),
            "note": shift.note,
            "named_worker": {"id": shift.named_worker.id, "name": shift.named_worker.full_name} if shift.named_worker else None,
            "cost_center": {"code": shift.cost_center.code, "name": shift.cost_center.name} if shift.cost_center else None,
            "standing_note": profile.standing_note if profile else "",
            "activity": visible_activity(shift, viewer),
            "time_system_sent": bool(shift.time_system_sent_at),
            "can": {
                "cancel": shift.status in (Shift.STATUS_OPEN, Shift.STATUS_FILLED) and viewer.can("shifts", "close"),
                "decide": shift.status == Shift.STATUS_OPEN and viewer.can("shifts", "decide"),
                "did_not_arrive": shift.status == Shift.STATUS_FILLED and bool(shift.supplier_id) and viewer.can("shifts", "change"),
            },
        }
    )
    if viewer.sees("rates") and shift.supplier_id:
        data["rate"] = _num(shift.rate)
        data["cost"] = _num(shift.cost)
    if viewer.sees("hours"):
        data["approved_hours"] = _num(shift.approved_hours)
        data["actual_start"] = shift.actual_start
        data["actual_end"] = shift.actual_end
    if viewer.sees("answers"):
        data["offers"] = [
            {
                "id": offer.id,
                "worker": offer.worker.full_name,
                "worker_id": offer.worker_id,
                "type": offer.worker.worker_type.name,
                "kind": offer.kind,
                "sent_at": offer.sent_at,
                "answer_by": offer.answer_by,
                "answer": offer.answer,
                "answer_label": offer.get_answer_display(),
                "answered_at": offer.answered_at,
                "by_phone": offer.answered_by_phone,
                "hours_after": _num(offer.hours_after) if viewer.sees("hours") else None,
                "over_overtime": bool(offer.hours_after and offer.hours_after > policy("shift.overtime_line_hours")) if viewer.sees("hours") else None,
            }
            for offer in shift.offers.select_related("worker", "worker__worker_type")
        ]
        data["supplier_requests"] = [
            {
                "supplier": r.supplier.name,
                "status": r.status,
                "status_label": services.request_status_label(r.status),
                "sent_at": r.sent_at,
                "sent_by": display_name(r.sent_by_user_id) or "Levv",
                "reminded_at": r.reminded_at,
                "offered": r.offered_worker.full_name if r.offered_worker else None,
                "checks": r.checks,
            }
            for r in shift.supplier_requests.select_related("supplier", "offered_worker")
        ]
    if data["can"]["decide"]:
        data["who_can_take"] = who_can_take(shift, viewer, now)
    return data


# --- The supplier's view (SHF-19, SHF-25, SHF-26) ----------------------------------


def supplier_shift(shift, viewer, now, *, with_candidates=False):
    supplier_id = viewer.supplier_id
    request = shift.supplier_requests.filter(supplier_id=supplier_id).order_by("-sent_at").first()
    line = match.line_for(request.supplier, shift.role, shift.site, services.local(shift.starts_at).date()) if request else None
    if shift.supplier_id == supplier_id and shift.status in (Shift.STATUS_FILLED, Shift.STATUS_WORKED, Shift.STATUS_INVOICED, Shift.STATUS_PAID):
        state = "filled_by_you"
    elif request and request.status == SupplierRequest.STATUS_OPEN and shift.status == Shift.STATUS_OPEN:
        state = "open"
    else:
        state = "covered"
    data = {
        "id": shift.id,
        "number": shift.number,
        "role": shift.role.name,
        "site": _site(shift.site),
        "starts_at": shift.starts_at,
        "ends_at": shift.ends_at,
        "hours": _num(shift.hours),
        "day_label": day_label(shift, now),
        "time_label": time_label(shift),
        "starts_in": _in_words(_minutes_until(shift.starts_at, now)),
        "needs": [r.name for r in shift.needs.all()],
        "rate": _num(line.bill_rate) if line else None,
        "currency": line.agreement.currency if line else None,
        "asked_for": request.asked_for.short_name if request and request.asked_for else None,
        "sent_at": request.sent_at if request else None,
        "state": state,
        "status": shift.status,
        "status_label": shift.get_status_display(),
        "past": shift.ends_at <= now,
        "worker": {"id": shift.filled_worker.id, "name": shift.filled_worker.full_name} if state == "filled_by_you" else None,
        "last_checks": request.checks if request else [],
        "last_offered": request.offered_worker.full_name if request and request.offered_worker else None,
    }
    if with_candidates and state == "open":
        able, unable = match.supplier_candidates(shift, request.supplier, now=now)
        data["able"] = [_candidate(c, viewer, supplier_view=True) for c in able]
        data["unable"] = [_candidate(c, viewer, supplier_view=True) for c in unable]
    return data


# --- The worker's view (SHF-45, SHF-23) -----------------------------------------------


def worker_offer(offer, now):
    shift = offer.shift
    profile = SiteProfile.objects.filter(site=shift.site).first()
    live = offer.answer == ShiftOffer.ANSWER_PENDING and shift.status == Shift.STATUS_OPEN and offer.answer_by > now
    return {
        "id": offer.id,
        "kind": offer.kind,
        "shift_number": shift.number,
        "site": _site(shift.site),
        "day_label": day_label(shift, now),
        "time_label": time_label(shift),
        "starts_at": shift.starts_at,
        "hours": _num(shift.hours),
        "role": shift.role.name,
        "standing_note": profile.standing_note if profile else "",
        "answer": offer.answer,
        "answer_label": offer.get_answer_display(),
        "answer_by": offer.answer_by,
        "answered_at": offer.answered_at,
        "live": live,
        "covered": shift.status != Shift.STATUS_OPEN and shift.filled_worker_id != offer.worker_id,
        "booked": shift.filled_worker_id == offer.worker_id,
    }


def worker_shift(shift, now):
    profile = SiteProfile.objects.filter(site=shift.site).first()
    return {
        "id": shift.id,
        "number": shift.number,
        "site": _site(shift.site),
        "day_label": day_label(shift, now),
        "time_label": time_label(shift),
        "starts_at": shift.starts_at,
        "ends_at": shift.ends_at,
        "hours": _num(shift.hours),
        "role": shift.role.name,
        "ask_for": profile.ask_for if profile else "",
        "standing_note": profile.standing_note if profile else "",
        "status": shift.status,
        "status_label": shift.get_status_display(),
        "past": shift.ends_at <= now,
        "came_through": shift.supplier.name if shift.supplier_id else None,
    }
