"""Who can take a shift (SHF-36, SHF-21, WFL-44 "Shift match").

Fixed rules decide who is on a list; nothing here is a judgement. The order
inside a list, and the sentence Nova writes about the best one (NOVA-17), are
worked out from the same facts.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.masterdata.models import SupplierAgreement, SupplierAgreementLine, SupplierCoverage
from apps.shifts.models import ShiftOffer
from apps.tenancy.services import policy, tenant_timezone, term
from apps.workforce import services as facts
from apps.workforce.models import Worker, WorkerType


def _fmt_time(value):
    return timezone.localtime(value, tenant_timezone()).strftime("%H:%M")


def _fmt_day(value):
    return value.strftime("%b %-d")


@dataclass
class Candidate:
    worker: Worker
    can: bool
    reasons: list = field(default_factory=list)
    hours_now: Decimal | None = None
    hours_after: Decimal | None = None
    contracted: Decimal | None = None
    over_overtime: bool = False
    over_contracted: bool = False
    site_shifts: int = 0
    site_last: object = None
    oriented_on: object = None
    named: bool = False
    declined_at: object = None
    cleared_until: object = None
    week_hours: Decimal | None = None
    nova: str = ""

    @property
    def shortfall(self):
        if self.contracted is None or self.hours_now is None:
            return Decimal("0")
        return self.contracted - self.hours_now


def check_worker(worker, shift, *, now=None, need_ids=None, site_names=None):
    """The fixed checks for one person and one shift."""
    now = now or timezone.now()
    day = timezone.localtime(shift.starts_at, tenant_timezone()).date()
    need_ids = need_ids if need_ids is not None else list(shift.needs.values_list("id", flat=True))
    proofs = facts.current_proofs(worker)
    candidate = Candidate(worker=worker, can=True, named=shift.named_worker_id == worker.id)

    if worker.left_on and worker.left_on <= day:
        candidate.reasons.append("Has left")

    if not worker.is_own_staff:
        candidate.cleared_until = worker.cleared_until
        if facts.is_blocked(worker):
            candidate.reasons.append("Not cleared to work")
        elif worker.clear_status != Worker.CLEAR_CLEARED:
            candidate.reasons.append("Still in onboarding")
        elif not facts.is_cleared_on(worker, day, proofs):
            until = facts.cleared_until(worker, proofs)
            candidate.reasons.append(f"Cleared only until {_fmt_day(until)}" if until else "A needed proof is missing")

    clash = facts.busy_blocks(worker, shift.starts_at, shift.ends_at, exclude_shift_id=shift.id).first()
    if clash:
        candidate.reasons.append(f"Already on a shift {_fmt_time(clash.starts_at)} to {_fmt_time(clash.ends_at)}")
    if facts.on_time_off(worker, shift.starts_at, shift.ends_at):
        candidate.reasons.append("On approved time off")

    _, missing = facts.holds_on(worker, need_ids, day, proofs)
    for requirement_id, proof in missing:
        name = (site_names or {}).get(requirement_id) or (proof.requirement.name if proof else "a qualification")
        if proof and proof.valid_until and proof.valid_until < day:
            candidate.reasons.append(f"{name} expired {_fmt_day(proof.valid_until)}")
        else:
            candidate.reasons.append(f"No {name.lower()}")

    if worker.is_own_staff:
        candidate.hours_now = facts.hours_in_period(worker, day, exclude_shift_id=shift.id)
        candidate.hours_after = candidate.hours_now + shift.hours
        candidate.contracted = worker.contracted_hours
        line = Decimal(str(policy("shift.overtime_line_hours")))
        candidate.over_overtime = candidate.hours_after > line
        candidate.over_contracted = bool(worker.contracted_hours and candidate.hours_after > worker.contracted_hours)
        if candidate.over_contracted:
            candidate.reasons.append(
                f"Would pass contracted hours ({candidate.hours_after.normalize():f} of {worker.contracted_hours.normalize():f})"
            )
    else:
        candidate.week_hours = facts.booked_hours_in_week(worker, day)

    known = facts.shifts_at_site(worker, shift.site_id, now)
    candidate.site_shifts = known.get("shifts", 0)
    candidate.site_last = known.get("last")
    candidate.oriented_on = known.get("oriented_on")
    candidate.can = not candidate.reasons
    return candidate


def _order(candidates):
    """Named person first, then people short of their hours, then people who
    know the site. Someone who declined goes to the bottom (SHF-48)."""
    return sorted(
        candidates,
        key=lambda c: (
            c.declined_at is not None,
            not c.named,
            -c.shortfall,
            -c.site_shifts,
            c.worker.last_name,
        ),
    )


def need_names(shift):
    return {r.id: r.name for r in shift.needs.all()}


def worker_reason(candidate, shift, names):
    """NOVA-17: the reason for the best person, in plain words."""
    parts = ["is free"]
    if names:
        parts.append("holds " + " and ".join(n.lower() for n in names))
    if candidate.site_shifts:
        parts.append(f"has worked {candidate.site_shifts} shifts at {shift.site.name}")
    if candidate.shortfall > 0:
        parts.append(f"is {candidate.shortfall.normalize():f} hours short this pay period")
    said = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return f"{candidate.worker.full_name} {said}."


def staff_lists(shift, *, now=None):
    """The company's own staff in the lists its worker types are set to."""
    names = need_names(shift)
    need_ids = list(names)
    declined = {
        offer.worker_id: offer.answered_at
        for offer in shift.offers.filter(answer__in=[ShiftOffer.ANSWER_DECLINED, ShiftOffer.ANSWER_EXPIRED])
    }
    lists = []
    for list_number in (
        WorkerType.objects.filter(shift_list__isnull=False, is_own_staff=True)
        .order_by("shift_list")
        .values_list("shift_list", flat=True)
        .distinct()
    ):
        types = list(WorkerType.objects.filter(shift_list=list_number, is_own_staff=True))
        workers = Worker.objects.filter(worker_type__in=types, supplier__isnull=True).exclude(
            status=Worker.STATUS_CLOSED
        )
        candidates = []
        for worker in workers.select_related("worker_type"):
            candidate = check_worker(worker, shift, now=now, need_ids=need_ids, site_names=names)
            candidate.declined_at = declined.get(worker.id)
            candidates.append(candidate)
        able = _order([c for c in candidates if c.can])
        unable = sorted([c for c in candidates if not c.can], key=lambda c: c.worker.last_name)
        if able and able[0].declined_at is None:
            able[0].nova = worker_reason(able[0], shift, list(names.values()))
        lists.append(
            {
                "number": list_number,
                "types": [t.key for t in types],
                "label": " and ".join(t.name for t in types),
                "able": able,
                "unable": unable,
            }
        )
    return lists


def line_for(supplier, role, site, on_day):
    """SUPP-27. The most specific line in force: the site, then the province,
    then the country. None means the supplier does not supply it there."""
    agreements = SupplierAgreement.objects.filter(
        supplier=supplier,
        status=SupplierAgreement.STATUS_PUBLISHED,
        valid_from__lte=on_day,
    ).filter(Q(valid_to__isnull=True) | Q(valid_to__gte=on_day))
    lines = SupplierAgreementLine.objects.filter(agreement__in=agreements, role=role).select_related("agreement", "site")
    for test in (
        lambda line: line.site_id == site.id,
        lambda line: line.site_id is None and line.state_province and line.state_province == site.state_province,
        lambda line: line.site_id is None and not line.state_province and line.country in ("", site.country),
    ):
        for line in lines:
            if test(line):
                return line
    return None


def supplier_workers(supplier):
    return Worker.objects.filter(Q(supplier=supplier) | Q(supplier_links__supplier=supplier)).distinct()


def supplier_list(shift, *, now=None):
    """SHF-15. Suppliers whose agreement covers the role at the site, the
    site's usual one first, each with how many of its people can take it."""
    from apps.masterdata.models import Supplier

    now = now or timezone.now()
    day = timezone.localtime(shift.starts_at, tenant_timezone()).date()
    names = need_names(shift)
    ranks = {
        row.supplier_id: row.rank
        for row in SupplierCoverage.objects.filter(site=shift.site, is_active=True).exclude(rank__isnull=True)
    }
    rows = []
    for supplier in Supplier.objects.filter(status=Supplier.STATUS_ACTIVE).order_by("name"):
        line = line_for(supplier, shift.role, shift.site, day)
        if line is None:
            continue
        people = [check_worker(w, shift, now=now, need_ids=list(names), site_names=names) for w in supplier_workers(supplier)]
        able = [c for c in people if c.can]
        know_site = [c for c in able if c.site_shifts]
        top = max(know_site, key=lambda c: c.site_shifts, default=None)
        rows.append(
            {
                "supplier": supplier,
                "line": line,
                "rank": ranks.get(supplier.id),
                "able": len(able),
                "know_site": len(know_site),
                "top": top,
            }
        )
    rows.sort(key=lambda r: (r["rank"] is None, r["rank"] or 0, -r["able"], r["supplier"].name))
    if rows:
        best = max(rows, key=lambda r: (r["able"], r["know_site"], -(r["rank"] or 99)))
        if best["able"]:
            need_text = " with " + " and ".join(n.lower() for n in names.values()) if names else ""
            sentence = f"{best['supplier'].name}: {best['able']} cleared people{need_text} are free"
            if best["rank"] == 1:
                sentence += f", and it is the usual {term('supplier').lower()} for {shift.site.name}"
            best["nova"] = sentence + "."
    return rows


def supplier_candidates(shift, supplier, *, now=None):
    """SHF-20, SHF-26. A supplier's own people for a shift: who can take it,
    the named person first, and who cannot with the reason."""
    names = need_names(shift)
    taken_off = {
        r.offered_worker_id: r.dropped_at
        for r in shift.supplier_requests.filter(supplier=supplier, dropped_at__isnull=False)
    }
    people = [check_worker(w, shift, now=now, need_ids=list(names), site_names=names) for w in supplier_workers(supplier)]
    for candidate in people:
        if candidate.worker.id in taken_off:
            candidate.reasons.insert(0, f"Taken off this shift at {_fmt_time(taken_off[candidate.worker.id])}")
            candidate.can = False
    able = _order([c for c in people if c.can])
    unable = sorted([c for c in people if not c.can], key=lambda c: c.worker.last_name)
    return able, unable


def offer_checks(worker, shift, *, now=None):
    """SHF-21. The four checks when a supplier offers a person, each with its
    result. Blocked is checked through every supplier."""
    day = timezone.localtime(shift.starts_at, tenant_timezone()).date()
    names = need_names(shift)
    proofs = facts.current_proofs(worker)
    _, missing = facts.holds_on(worker, list(names), day, proofs)
    clash = facts.busy_blocks(worker, shift.starts_at, shift.ends_at, exclude_shift_id=shift.id).first()
    checks = [
        {
            "key": "cleared",
            "label": "Cleared on the day of the shift",
            "passed": worker.clear_status == Worker.CLEAR_CLEARED and facts.is_cleared_on(worker, day, proofs),
        },
        {
            "key": "holds_needs",
            "label": "Holds what the shift needs on that day",
            "passed": not missing,
            "detail": ", ".join(names.get(rid, "") for rid, _ in missing),
        },
        {
            "key": "not_booked",
            "label": f"Not booked at that time, through any {term('supplier').lower()}",
            "passed": clash is None,
        },
        {
            "key": "not_blocked",
            "label": f"Not blocked through another {term('supplier').lower()}",
            "passed": not facts.is_blocked(worker),
        },
    ]
    return checks
