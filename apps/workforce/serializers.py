"""What each person is sent about a worker (WKR-06, WKR-12, WKR-33, SHF-43).

A supervisor sees no hours or overtime. A supplier sees only its own people
and never a reason that came from another supplier. Documents themselves are
never sent here: only the result, the date and who confirmed (WKR-32).
"""

from django.utils import timezone

from apps.audit.services import activity_for, serialize_activity
from apps.policies.models import WorkflowRequirement
from apps.shifts.models import Shift
from apps.tenancy.services import local_now, policy, term
from apps.workforce import services as facts
from apps.workforce.models import Worker, WorkerProof

STATE_LABELS = {
    "held": "Held",
    "waiting": "Waiting for the supplier",
    "sent_back": "Sent back",
    "expired": "Expired",
    "not_held": "Not held",
}


def _num(value):
    return float(value) if value is not None else None


def clear_label(worker):
    if worker.is_own_staff:
        return None
    return dict(Worker.CLEAR_CHOICES).get(worker.clear_status, "")


def works_for(worker):
    if worker.supplier_id:
        return worker.supplier.name
    from apps.tenancy.services import get_profile

    profile = get_profile()
    return profile.display_name if profile else "The company"


def last_shift(worker, now=None):
    now = now or timezone.now()
    shift = (
        Shift.objects.filter(filled_worker=worker, starts_at__lte=now)
        .exclude(status__in=[Shift.STATUS_CANCELLED, Shift.STATUS_NOT_FILLED])
        .order_by("-starts_at")
        .first()
    )
    return {"date": shift.starts_at, "site": shift.site.name} if shift else None


def worker_row(worker, viewer=None, now=None):
    from apps.workforce.onboarding import progress

    row = {
        "id": worker.id,
        "number": worker.number,
        "name": worker.full_name,
        "role": worker.role.name if worker.role_id else "",
        "type": {"key": worker.worker_type.key, "name": worker.worker_type.name},
        "works_for": works_for(worker),
        "own_staff": worker.is_own_staff,
        "status": worker.status,
        "status_label": worker.get_status_display(),
        "clear_status": worker.clear_status or None,
        "clear_label": clear_label(worker),
        "cleared_until": worker.cleared_until,
        "home_site": worker.home_site.name if worker.home_site_id else None,
        "last_shift": last_shift(worker, now),
        "qualifications": qualification_rows(worker, only_held=True),
    }
    if worker.status == Worker.STATUS_ONBOARDING:
        row["onboarding"] = {**progress(worker), "stage": worker.onboarding_stage, "stage_label": stage_label(worker)}
    if worker.possible_duplicate_of_id and viewer and viewer.side == "company":
        row["possible_duplicate_of"] = {"id": worker.possible_duplicate_of_id, "name": worker.possible_duplicate_of.full_name}
    return row


def qualification_rows(worker, only_held=False, on_day=None):
    on_day = on_day or local_now().date()
    proofs = facts.current_proofs(worker)
    rows = []
    for requirement in WorkflowRequirement.objects.filter(is_qualification=True, is_active=True):
        proof = proofs.get(requirement.id)
        state = facts.proof_state(proof, on_day)
        if only_held and state not in ("held", "waiting", "expired"):
            continue
        rows.append({"id": requirement.id, "name": requirement.name, "state": state, "state_label": STATE_LABELS[state], "valid_until": proof.valid_until if proof else None})
    return rows


def proof_rows(worker, *, with_files=False, on_day=None):
    """WKR-18, WKR-32. Each needed thing: held or not, valid until, who
    uploaded it and who confirmed it. Anything about to expire first."""
    on_day = on_day or local_now().date()
    proofs = facts.current_proofs(worker)
    notice = int(policy("clearance.expiry_notice_days"))
    rows = []
    for requirement in WorkflowRequirement.objects.filter(is_active=True).exclude(kind=WorkflowRequirement.KIND_CERTIFICATES):
        if requirement.kind == WorkflowRequirement.KIND_DETAILS:
            continue
        proof = proofs.get(requirement.id)
        if proof is None and not (requirement.needed_to_clear or requirement.is_qualification):
            continue
        state = facts.proof_state(proof, on_day)
        soon = bool(proof and proof.valid_until and 0 <= (proof.valid_until - on_day).days <= notice)
        row = {
            "requirement_id": requirement.id,
            "name": requirement.name,
            "kind": requirement.kind,
            "needed_to_clear": requirement.needed_to_clear,
            "is_qualification": requirement.is_qualification,
            "expires": requirement.expires,
            "state": state,
            "state_label": STATE_LABELS[state],
            "valid_until": proof.valid_until if proof else None,
            "expires_soon": soon,
            "uploaded_by": proof.uploaded_by_label if proof else None,
            "uploaded_at": proof.uploaded_at if proof else None,
            "confirmed_by": proof.confirmed_by_label if proof else None,
            "confirmed_at": proof.confirmed_at if proof else None,
            "proof_id": proof.id if proof else None,
        }
        if with_files and proof:
            row["file_name"] = proof.file_name
            row["has_file"] = bool(proof.file)
        rows.append(row)
    rows.sort(key=lambda r: (not r["expires_soon"], r["state"] == "held", r["name"]))
    return rows


def site_rows(worker, now=None):
    return [
        {
            "site_id": entry["site_id"],
            "site": entry["site"],
            "shifts": entry["shifts"],
            "last": entry["last"],
            "oriented_on": entry.get("oriented_on"),
            "oriented_by": entry.get("oriented_by"),
        }
        for entry in sorted(facts.site_history(worker, now).values(), key=lambda e: -e["shifts"])
    ]


def shift_rows(worker, viewer, now=None):
    now = now or timezone.now()
    rows = []
    for shift in Shift.objects.filter(filled_worker=worker).select_related("site", "supplier").order_by("-starts_at")[:40]:
        row = {
            "id": shift.id,
            "number": shift.number,
            "site": shift.site.name,
            "starts_at": shift.starts_at,
            "ends_at": shift.ends_at,
            "status": shift.status,
            "status_label": shift.get_status_display(),
            "came_through": shift.supplier.name if shift.supplier_id else None,
        }
        if viewer.sees("hours"):
            row["hours"] = _num(shift.hours)
        rows.append(row)
    return rows


def hours_block(worker, now=None):
    """WKR-31, WKR-33: own staff only, and only for those who see hours."""
    today = local_now(now).date()
    start, end = facts.pay_period(today)
    booked = [
        {"starts_at": b.starts_at, "ends_at": b.ends_at, "hours": _num(b.hours), "site": b.site.name if b.site_id else None, "source": b.source}
        for b in worker.schedule.filter(starts_at__gte=timezone.now()).select_related("site")[:10]
    ]
    return {
        "period_start": start,
        "period_end": end,
        "contracted": _num(worker.contracted_hours),
        "so_far": _num(facts.hours_in_period(worker, today)),
        "overtime_line": policy("shift.overtime_line_hours"),
        "next_shifts": booked,
        "time_off": [{"starts_on": t.starts_on, "ends_on": t.ends_on, "note": t.note} for t in worker.time_off.filter(ends_on__gte=today)],
    }


def visible_checks(checks, viewer):
    """WKR-28: a supplier sees Onboarding, Cleared or Not cleared, never a
    reason that came from another supplier, so the block check is left out."""
    if viewer is not None and viewer.side == "supplier":
        return [c for c in checks if c["key"] != "not_blocked"]
    return checks


def stage_label(worker):
    return {
        Worker.STAGE_INVITED: "Invited",
        Worker.STAGE_TASKS: "Doing their tasks",
        Worker.STAGE_WITH_SUPPLIER: f"With the {term('supplier').lower()} to confirm",
        Worker.STAGE_FINAL_YES: "With the company for the final yes",
        Worker.STAGE_DONE: "Done",
    }.get(worker.onboarding_stage, "")


def worker_detail(worker, viewer, now=None):
    from apps.workforce.onboarding import clearance_checks, progress

    now = now or timezone.now()
    data = worker_row(worker, viewer, now)
    data.update(
        {
            "first_name": worker.first_name,
            "last_name": worker.last_name,
            "supplier_ref": worker.supplier_ref if viewer.side != "worker" else None,
            "sites": site_rows(worker, now),
            "shifts": shift_rows(worker, viewer, now),
            "qualifications": qualification_rows(worker),
            "activity": [serialize_activity(e) for e in activity_for(worker)],
            "hr": {"sent_at": worker.hr_sent_at, "reference": worker.hr_reference} if worker.hr_sent_at else None,
        }
    )
    if worker.is_own_staff:
        if viewer.sees("hours"):
            data["hours"] = hours_block(worker, now)
    else:
        data["proofs"] = proof_rows(worker)
        data["clear"] = {
            "status": worker.clear_status,
            "label": clear_label(worker),
            "at": worker.clear_status_at,
            "by": worker.cleared_by_label,
            "until": worker.cleared_until,
            "reason": worker.clear_reason if viewer.side == "company" else None,
            "checks": visible_checks(clearance_checks(worker), viewer),
            "stage": worker.onboarding_stage,
            "stage_label": stage_label(worker),
            "note": worker.onboarding_note,
            "progress": progress(worker),
            "supplier_confirmed_at": worker.supplier_confirmed_at,
            "supplier_confirmed_by": worker.supplier_confirmed_by_label,
        }
        if viewer.side == "company":
            data["concerns"] = [
                {
                    "occurred_on": c.occurred_on,
                    "site": c.site.name if c.site_id else None,
                    "what_happened": c.what_happened,
                    "serious": c.serious,
                    "supplier": c.supplier.name if c.supplier_id else None,
                    "recorded_by": c.recorded_by_label,
                }
                for c in worker.concerns.select_related("site", "supplier")
            ]
            data["concern_limit"] = {"count": policy("clearance.concern_limit"), "serious": policy("clearance.serious_concern_limit")}
            data["works_through"] = [link.supplier.name for link in worker.supplier_links.select_related("supplier")]
    return data


def task_rows(worker):
    rows = []
    for task in worker.onboarding_tasks.select_related("requirement"):
        requirement = task.requirement
        row = {
            "id": task.id,
            "name": requirement.name,
            "description": requirement.description,
            "kind": requirement.kind,
            "expires": requirement.expires,
            "status": task.status,
            "sent_back_reason": task.sent_back_reason,
            "done_at": task.done_at,
            "supplier_checked_at": task.supplier_checked_at,
        }
        if requirement.kind == WorkflowRequirement.KIND_CERTIFICATES:
            row["options"] = [{"id": r.id, "name": r.name} for r in WorkflowRequirement.objects.filter(is_qualification=True, is_active=True)]
            row["uploaded"] = [
                {"name": p.requirement.name, "valid_until": p.valid_until, "file_name": p.file_name}
                for p in worker.proofs.filter(requirement__is_qualification=True, replaced_by__isnull=True).select_related("requirement")
            ]
        elif requirement.kind == WorkflowRequirement.KIND_DOCUMENT:
            proof = worker.proofs.filter(requirement=requirement, replaced_by__isnull=True).first()
            row["uploaded"] = [{"name": requirement.name, "valid_until": proof.valid_until, "file_name": proof.file_name}] if proof else []
        rows.append(row)
    return rows
