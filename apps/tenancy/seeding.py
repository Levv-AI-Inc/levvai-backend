"""Loading a pack's sample data (``tenants/<pack>/seed/*.toml``) into its tenant.

The loader is product code and knows only product records. A pack's seed
files hold the data. Times in the story are written relative to an anchor
(the moment the seed runs, unless one is given), so the sample day is always
"today":

    "+2h08m"      two hours and eight minutes after the anchor
    "-21m"        21 minutes before it
    "07:00"       07:00 on the anchor's day
    "+18d 07:00"  07:00, 18 days after the anchor's day
    "+180d"       (a date) 180 days after the anchor's day
"""

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import Membership, SupplierContactAccess, User, WorkerEngagement, WorkerInvite, WorkerProfile
from apps.audit.models import AuditEvent
from apps.masterdata.models import (
    BusinessUnit,
    Company,
    CostCenter,
    LegalEntity,
    RoleDefinition,
    Site,
    Supplier,
    SupplierAgreement,
    SupplierAgreementLine,
    SupplierCoverage,
)
from apps.people.models import MembershipSite, Team, TeamMember
from apps.policies.models import WorkflowRequirement
from apps.shifts.models import Shift, ShiftOffer, SiteProfile, SupplierRequest
from apps.shifts.services import routing_snapshot
from apps.tenancy.packs import load_seed
from apps.tenancy.services import reserve_number, tenant_timezone, term
from apps.workforce import services as facts
from apps.workforce.models import (
    OnboardingTask,
    PerformanceConcern,
    ScheduleBlock,
    SiteKnowledge,
    TimeOff,
    Worker,
    WorkerProof,
    WorkerSupplierLink,
    WorkerType,
)

_DURATION = re.compile(r"^([+-])(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?$")
_DAY_CLOCK = re.compile(r"^(?:([+-]?\d+)d\s*)?(\d{1,2}):(\d{2})$")
_DAYS = re.compile(r"^([+-]\d+)d$")


@dataclass
class SeedContext:
    anchor: datetime
    password: str
    sites: dict = field(default_factory=dict)
    roles: dict = field(default_factory=dict)
    cost_centers: dict = field(default_factory=dict)
    requirements: dict = field(default_factory=dict)
    users: dict = field(default_factory=dict)
    suppliers: dict = field(default_factory=dict)
    workers: dict = field(default_factory=dict)
    invites: list = field(default_factory=list)
    shift_numbers: list = field(default_factory=list)

    def at(self, spec):
        """A moment from a story time."""
        spec = str(spec).strip()
        found = _DURATION.match(spec)
        if found:
            sign = -1 if found.group(1) == "-" else 1
            days, hours, minutes = (int(found.group(i) or 0) for i in (2, 3, 4))
            return self.anchor + sign * timedelta(days=days, hours=hours, minutes=minutes)
        found = _DAY_CLOCK.match(spec)
        if found:
            day = self.anchor.date() + timedelta(days=int(found.group(1) or 0))
            return datetime(day.year, day.month, day.day, int(found.group(2)), int(found.group(3)), tzinfo=tenant_timezone())
        raise ValueError(f"Unreadable story time: {spec}")

    def day(self, spec):
        """A date from a story date."""
        if spec is None or spec == "":
            return None
        if isinstance(spec, date):
            return spec
        found = _DAYS.match(str(spec).strip())
        if found:
            return self.anchor.date() + timedelta(days=int(found.group(1)))
        return date.fromisoformat(str(spec))


def make_anchor(value=None):
    zone = tenant_timezone()
    if value:
        moment = datetime.fromisoformat(value)
        return moment.replace(tzinfo=zone) if moment.tzinfo is None else moment
    return timezone.localtime(timezone.now(), zone).replace(second=0, microsecond=0)


@transaction.atomic
def seed_pack(pack, *, anchor=None, password=None):
    ctx = SeedContext(anchor=make_anchor(anchor), password=password or pack.get("seed", {}).get("password", "Levv-Demo-2027!"))
    ctx.requirements = {r.code: r for r in WorkflowRequirement.objects.all()}
    seed_organization(ctx, load_seed(pack, "organization.toml"))
    seed_people(ctx, load_seed(pack, "people.toml"))
    seed_suppliers(ctx, load_seed(pack, "agencies.toml"))
    workers = load_seed(pack, "workers.toml")
    seed_workers(ctx, workers)
    seed_story(ctx, load_seed(pack, "story.toml"))
    seed_worker_hours(ctx, workers)
    for worker in Worker.objects.filter(supplier__isnull=False):
        facts.refresh_cleared_until(worker)
    return ctx


# --- Organisation ---------------------------------------------------------------------


def seed_organization(ctx, data):
    company, _ = Company.objects.get_or_create(name=data["company"]["name"])
    for entity in data.get("legal_entities", []):
        LegalEntity.objects.update_or_create(
            id=entity["id"], defaults={"name": entity["name"], "country": entity["country"], "currency": entity["currency"]}
        )
    for unit in data.get("business_units", []):
        BusinessUnit.objects.update_or_create(
            code=unit["code"], defaults={"name": unit["name"], "legal_entity_id": unit.get("legal_entity", ""), "company": company}
        )
    for cc in data.get("cost_centers", []):
        ctx.cost_centers[cc["code"]], _ = CostCenter.objects.update_or_create(
            code=cc["code"],
            defaults={
                "name": cc["name"],
                "owner_email": cc.get("owner_email", "finance@example.test"),
                "business_unit": BusinessUnit.objects.filter(code=cc.get("business_unit")).first(),
                "currency": cc.get("currency", "CAD"),
                "legal_entity_id": cc.get("legal_entity", ""),
            },
        )
    for role in data.get("job_roles", []):
        ctx.roles[role["code"]], _ = RoleDefinition.objects.update_or_create(
            code=role["code"],
            defaults={
                "name": role["name"],
                "description": role.get("description", ""),
                "country": role.get("country", "CA"),
                "default_currency": role.get("currency", "CAD"),
                "default_unit": role.get("unit", "hour"),
            },
        )
    for spec in data.get("sites", []):
        site, _ = Site.objects.update_or_create(
            code=spec["code"],
            defaults={
                "name": spec["name"],
                "address_line1": spec["address"],
                "city": spec["city"],
                "state_province": spec["province"],
                "country": spec.get("country", "CA"),
                "postal_code": spec.get("postal_code", ""),
                "timezone": spec.get("timezone", str(tenant_timezone())),
                "currency": spec.get("currency", "CAD"),
                "legal_entity": LegalEntity.objects.filter(id=spec.get("legal_entity")).first(),
            },
        )
        profile, _ = SiteProfile.objects.update_or_create(
            site=site,
            defaults={
                "program_kind": spec.get("program_kind", ""),
                "cost_center": ctx.cost_centers.get(spec.get("cost_center")),
                "standing_note": spec.get("standing_note", ""),
                "ask_for": spec.get("ask_for", ""),
            },
        )
        profile.needs.set([ctx.requirements[code] for code in spec.get("needs", [])])
        ctx.sites[spec["code"]] = site


# --- People who sign in -----------------------------------------------------------------


def _user(ctx, email, first, last, *, title="", superuser=False):
    user, _ = User.objects.get_or_create(username=email, defaults={"email": email})
    user.email, user.first_name, user.last_name, user.title = email, first, last, title
    user.is_active = True
    user.is_superuser = superuser
    user.is_staff = superuser
    user.set_password(ctx.password)
    user.save()
    return user


def seed_people(ctx, data):
    tenant = connection.tenant
    for spec in data.get("users", []):
        user = _user(ctx, spec["email"], spec["first_name"], spec["last_name"], title=spec.get("title", ""), superuser=spec.get("levv_staff", False))
        sites = [ctx.sites[code] for code in spec.get("sites", [])]
        primary = ctx.sites.get(spec.get("primary_site")) or (sites[0] if sites else None)
        membership, _ = Membership.objects.update_or_create(
            user=user,
            tenant=tenant,
            defaults={"role": spec["role"], "status": Membership.STATUS_ACTIVE, "is_active": True, "site_id": primary.id if primary else None, "supplier_id": None},
        )
        MembershipSite.objects.filter(membership_id=membership.id).delete()
        for site in ([primary] if primary else []) + [s for s in sites if s != primary]:
            MembershipSite.objects.create(membership_id=membership.id, user_id=user.id, site=site, is_primary=site == primary)
        for team_key in spec.get("teams", []):
            TeamMember.objects.get_or_create(team=Team.objects.get(key=team_key), membership_id=membership.id, defaults={"user_id": user.id})
        ctx.users[spec["email"]] = user


# --- Suppliers, their contacts and agreements --------------------------------------------


def seed_suppliers(ctx, data):
    tenant = connection.tenant
    for spec in data.get("agencies", []):
        supplier, _ = Supplier.objects.update_or_create(
            supplier_code=spec["code"],
            defaults={
                "name": spec["name"],
                "legal_name": spec.get("legal_name", ""),
                "supplier_type": Supplier.TYPE_STAFFING,
                "category": spec.get("category", "Temporary help agency"),
                "owner_name": spec.get("owner", ""),
                "status": Supplier.STATUS_ACTIVE,
                "email": spec.get("email", ""),
                "hq_country": "CA",
                "service_type": "shift_cover",
                "licence_number": spec.get("licence_number", ""),
                "licence_valid_until": ctx.day(spec.get("licence_valid_until")),
                "insurance_valid_until": ctx.day(spec.get("insurance_valid_until")),
                "after_hours_phone": spec.get("after_hours_phone", ""),
                "payment_terms_days": spec.get("payment_terms_days"),
                "invoice_frequency": spec.get("invoice_frequency", Supplier.INVOICE_WEEKLY),
                "invoice_creator": spec.get("invoice_creator", Supplier.INVOICE_BY_SUPPLIER),
                "source_identifier": spec.get("vendor_reference", ""),
            },
        )
        ctx.suppliers[spec["code"]] = supplier
        for contact in spec.get("contacts", []):
            user = _user(ctx, contact["email"], contact["first_name"], contact["last_name"], title=contact.get("title", ""))
            membership, _ = Membership.objects.update_or_create(
                user=user,
                tenant=tenant,
                defaults={"role": Membership.ROLE_SUPPLIER, "supplier_id": supplier.id, "status": Membership.STATUS_ACTIVE, "is_active": True},
            )
            SupplierContactAccess.objects.update_or_create(
                tenant=tenant,
                supplier_id=supplier.id,
                email=user.email,
                defaults={"membership": membership, "status": SupplierContactAccess.STATUS_ACTIVE},
            )
            ctx.users[contact["email"]] = user
        if spec.get("agreement"):
            terms = spec["agreement"]
            agreement, _ = SupplierAgreement.objects.update_or_create(
                number=terms["number"],
                defaults={
                    "supplier": supplier,
                    "name": terms["name"],
                    "valid_from": ctx.day(terms["valid_from"]),
                    "valid_to": ctx.day(terms.get("valid_to")),
                    "currency": terms.get("currency", "CAD"),
                    "file_name": terms.get("file", ""),
                    "status": SupplierAgreement.STATUS_PUBLISHED,
                },
            )
            agreement.lines.all().delete()
            for line in terms.get("lines", []):
                SupplierAgreementLine.objects.create(
                    agreement=agreement,
                    role=ctx.roles[line["role"]],
                    site=ctx.sites.get(line.get("site")),
                    state_province=line.get("province", ""),
                    country=line.get("country", "CA"),
                    bill_rate=Decimal(str(line["rate"])) if line.get("rate") is not None else None,
                    overtime_multiple=Decimal(str(line.get("overtime_multiple", 1.5))),
                )
        for site_code, rank in spec.get("site_order", {}).items():
            for role in ctx.roles.values():
                SupplierCoverage.objects.update_or_create(
                    supplier=supplier, role=role, site=ctx.sites[site_code], defaults={"rank": rank, "is_active": True}
                )


# --- Workers ---------------------------------------------------------------------------


def _proof(ctx, worker, code, valid_until, *, confirmed_by="", source=None):
    requirement = ctx.requirements[code]
    uploaded = ctx.anchor - timedelta(days=60)
    WorkerProof.objects.create(
        worker=worker,
        requirement=requirement,
        valid_until=ctx.day(valid_until) if valid_until not in (True, None) else None,
        source=source or (WorkerProof.SOURCE_LOADED if worker.is_own_staff else WorkerProof.SOURCE_WORKER),
        file_name=f"{code.lower()}-{worker.last_name.lower()}.pdf" if not worker.is_own_staff else "",
        uploaded_by_label=worker.full_name if not worker.is_own_staff else "Staff file",
        uploaded_at=uploaded,
        confirmed_by_label=confirmed_by,
        confirmed_at=uploaded + timedelta(days=1) if confirmed_by else None,
    )


def _login(ctx, worker):
    user = _user(ctx, worker.email, worker.first_name, worker.last_name)
    profile, _ = WorkerProfile.objects.get_or_create(user=user)
    WorkerEngagement.objects.update_or_create(
        worker_profile=profile,
        tenant=connection.tenant,
        engagement_type=WorkerEngagement.TYPE_SHIFT_COVER,
        worker_record_id=worker.id,
        defaults={
            "status": WorkerEngagement.STATUS_ACTIVE,
            "supplier_id": worker.supplier_id,
            "supplier_name": worker.supplier.name if worker.supplier_id else "",
            "client_name": connection.tenant.name,
            "role_name": worker.role.name if worker.role_id else "",
            "activated_at": timezone.now(),
        },
    )
    worker.user_id = user.id
    worker.save(update_fields=["user_id"])


def seed_workers(ctx, data):
    from apps.tenancy.services import next_number
    from apps.workforce.onboarding import create_tasks

    types = {t.key: t for t in WorkerType.objects.all()}
    default_role = next(iter(ctx.roles.values()), None)
    for spec in data.get("workers", []):
        supplier = ctx.suppliers.get(spec.get("supplier"))
        contact = spec.get("confirmed_by") or (supplier and _first_contact_label(supplier))
        clear = spec.get("clear", "cleared") if supplier else ""
        worker = Worker.objects.create(
            number=next_number("WK", width=5),
            first_name=spec["first_name"],
            last_name=spec["last_name"],
            date_of_birth=ctx.day(spec.get("date_of_birth")),
            email=spec["email"],
            mobile=spec.get("mobile", ""),
            address=spec.get("address", ""),
            emergency_contact=spec.get("emergency_contact", ""),
            worker_type=types[spec["type"]],
            supplier=supplier,
            supplier_ref=spec.get("supplier_ref", ""),
            role=ctx.roles.get(spec.get("role")) or default_role,
            home_site=ctx.sites.get(spec.get("home_site")),
            status=Worker.STATUS_ONBOARDING if clear == "onboarding" else Worker.STATUS_ACTIVE,
            clear_status=clear,
            clear_status_at=ctx.anchor - timedelta(days=90) if clear else None,
            clear_reason=spec.get("clear_reason", ""),
            cleared_by_label=spec.get("cleared_by", "") if clear == "cleared" else "",
            contracted_hours=Decimal(str(spec["contracted_hours"])) if spec.get("contracted_hours") is not None else None,
            onboarding_stage=spec.get("stage", "done" if clear == "cleared" else ""),
            supplier_confirmed_at=ctx.anchor - timedelta(days=90) if clear == "cleared" else None,
            supplier_confirmed_by_label=contact or "" if clear == "cleared" else "",
            hr_reference=spec.get("hr_reference", ""),
            hr_sent_at=ctx.anchor - timedelta(days=89) if spec.get("hr_reference") else None,
            source="seed",
        )
        if supplier:
            WorkerSupplierLink.objects.create(worker=worker, supplier=supplier, supplier_ref=spec.get("supplier_ref", ""))
        confirmed = contact if clear in ("cleared", "not_cleared") else ""
        for code, until in (spec.get("proofs") or {}).items():
            _proof(ctx, worker, code, until, confirmed_by=confirmed)
        for code, until in (spec.get("qualifications") or {}).items():
            _proof(ctx, worker, code, until, confirmed_by=confirmed)
        for site_code, when in (spec.get("oriented") or {}).items():
            SiteKnowledge.objects.create(worker=worker, site=ctx.sites[site_code], oriented_on=ctx.day(when), oriented_by_label=spec.get("oriented_by", ""))
        for start, end in spec.get("time_off", []):
            TimeOff.objects.create(worker=worker, starts_on=ctx.day(start), ends_on=ctx.day(end), note="Approved time off")
        for concern in spec.get("concerns", []):
            PerformanceConcern.objects.create(
                worker=worker,
                occurred_on=ctx.day(concern["on"]),
                site=ctx.sites.get(concern.get("site")),
                what_happened=concern["what"],
                serious=concern.get("serious", False),
                supplier=supplier,
                recorded_by_label=concern.get("by", ""),
            )
        if clear == "onboarding":
            create_tasks(worker)
            done = set(spec.get("tasks_done", []))
            for task in worker.onboarding_tasks.select_related("requirement"):
                if task.requirement.code in done:
                    task.status, task.done_at = OnboardingTask.STATUS_DONE, ctx.anchor - timedelta(days=1)
                    task.save()
            if spec.get("stage") == Worker.STAGE_FINAL_YES:
                worker.supplier_confirmed_at = ctx.anchor - timedelta(hours=3)
                worker.supplier_confirmed_by_label = contact or ""
                worker.onboarding_submitted_at = ctx.anchor - timedelta(hours=5)
                worker.save()
                worker.proofs.update(confirmed_at=ctx.anchor - timedelta(hours=3), confirmed_by_label=contact or "")
            if spec.get("invite_only"):
                from apps.workforce.onboarding import _placeholder_profile

                invite = WorkerInvite.objects.create(
                    worker_profile=_placeholder_profile(worker),
                    tenant=connection.tenant,
                    worker_record_id=worker.id,
                    email=worker.email,
                    expires_at=timezone.now() + timedelta(days=14),
                )
                ctx.invites.append((worker, invite.token))
        if spec.get("login"):
            _login(ctx, worker)
        ctx.workers[spec["key"] if spec.get("key") else f"{spec['first_name']} {spec['last_name']}"] = worker
        for site_code, count in (spec.get("site_history") or {}).items():
            _history(ctx, worker, ctx.sites[site_code], count, last=spec.get("last_at", {}).get(site_code))


def _first_contact_label(supplier):
    membership = Membership.objects.filter(tenant_id=connection.tenant.id, role=Membership.ROLE_SUPPLIER, supplier_id=supplier.id).select_related("user").first()
    if not membership:
        return supplier.name
    return f"{membership.user.first_name} {membership.user.last_name}, {supplier.name}"


def _history(ctx, worker, site, count, last=None):
    """Past shifts the person worked at a site, before the current pay period,
    so 'knows the site' is counted from real shifts (WKR-27)."""
    from apps.shifts import match

    period_start, _ = facts.pay_period(ctx.anchor.date())
    day = (ctx.day(last) if last else period_start - timedelta(days=1)) + timedelta(days=3)
    role = worker.role or next(iter(ctx.roles.values()))
    placed = 0
    while placed < count:
        day -= timedelta(days=3)
        starts = datetime(day.year, day.month, day.day, 7, 0, tzinfo=tenant_timezone())
        # One person is never at two sites at once: skip a day already booked.
        if facts.busy_blocks(worker, starts, starts + timedelta(hours=8)).exists():
            day += timedelta(days=2)
            continue
        placed += 1
        shift = _new_shift(ctx, site, role, starts, starts + timedelta(hours=8), requested_at=starts - timedelta(days=2), number_year=day.year)
        line = match.line_for(worker.supplier, role, site, day) if worker.supplier_id else None
        shift.status = Shift.STATUS_WORKED
        shift.stage = Shift.STAGE_DONE
        shift.filled_worker = worker
        shift.filled_via = Shift.FILLED_SUPPLIER if worker.supplier_id else Shift.FILLED_ASSIGNED
        shift.filled_at = starts - timedelta(days=1)
        shift.supplier = worker.supplier
        shift.agreement_line = line
        shift.rate = line.bill_rate if line else None
        shift.cost = (line.bill_rate * shift.hours) if line and line.bill_rate else None
        shift.approved_hours = Decimal("7.5")
        shift.actual_start, shift.actual_end = starts + timedelta(minutes=2), starts + timedelta(hours=8, minutes=4)
        shift.approved_by_label = "Time system"
        shift.save()
        ScheduleBlock.objects.create(worker=worker, starts_at=shift.starts_at, ends_at=shift.ends_at, hours=shift.hours, site=site, source=ScheduleBlock.SOURCE_LEVV, shift_id=shift.id)


# --- The story of the sample day ---------------------------------------------------------


_next_history_number = {}


def _new_shift(ctx, site, role, starts, ends, *, requested_at, number=None, number_year=None, requested_by=None, reason="sick_call", note="", needs=None):
    year = number_year or ctx.anchor.year
    if number is None:
        _next_history_number[year] = _next_history_number.get(year, 100) + 1
        number = _next_history_number[year]
    ctx.shift_numbers.append((year, number))
    profile = SiteProfile.objects.filter(site=site).first()
    shift = Shift.objects.create(
        number=f"SH-{year}-{number:05d}",
        request_key=f"seed{year}{number}",
        site=site,
        cost_center=profile.cost_center if profile else None,
        role=role,
        starts_at=starts,
        ends_at=ends,
        hours=(Decimal((ends - starts).total_seconds()) / Decimal(3600)).quantize(Decimal("0.01")),
        reason=reason,
        note=note,
        requested_by_user_id=requested_by.id if requested_by else None,
        requested_at=requested_at,
        stage_started_at=requested_at,
        routing=routing_snapshot(),
    )
    shift.needs.set(needs if needs is not None else (profile.needs.all() if profile else []))
    return shift


def _activity(shift, at, summary, *, actor=None, action="seed"):
    event = AuditEvent.objects.create(
        actor=actor,
        tenant=connection.tenant,
        action=action,
        object_type=shift._meta.label_lower,
        object_id=str(shift.pk),
        payload_hash="seed",
        summary=summary,
        actor_label=(f"{actor.first_name} {actor.last_name}" if actor else "Levv"),
    )
    AuditEvent.objects.filter(pk=event.pk).update(timestamp=at)


def _hhmm(moment):
    return timezone.localtime(moment, tenant_timezone()).strftime("%H:%M")


def seed_story(ctx, data):
    from apps.shifts.match import line_for

    team = Team.objects.first()
    team_word = team.name.lower() if team else "team"
    for spec in data.get("shifts", []):
        site = ctx.sites[spec["site"]]
        role = ctx.roles[spec.get("role")] if spec.get("role") else next(iter(ctx.roles.values()))
        starts = ctx.at(spec["start"])
        ends = starts + timedelta(hours=float(spec.get("hours", 8)))
        requested_at = ctx.at(spec.get("requested_at", "-1h"))
        requester = ctx.users.get(spec.get("requested_by"))
        needs = [ctx.requirements[c] for c in spec["needs"]] if "needs" in spec else None
        shift = _new_shift(
            ctx, site, role, starts, ends, requested_at=requested_at, number=spec.get("number"), requested_by=requester,
            reason=spec.get("reason", "sick_call"), note=spec.get("note", ""), needs=needs,
        )
        reason_label = dict(Shift.REASON_CHOICES)[shift.reason].lower()
        who = f"{requester.first_name} {requester.last_name}" if requester else "Levv"
        _activity(shift, requested_at, f"{who} sent the request. Reason: {reason_label}.", actor=requester, action="requested")
        _activity(shift, requested_at, f"Levv told the {team_word}.", action="team_told")
        state = spec.get("state", "new")
        scheduler = ctx.users.get(spec.get("by"))
        worker = ctx.workers.get(spec.get("worker"))
        supplier = ctx.suppliers.get(spec.get("supplier"))
        at = ctx.at(spec["at"]) if spec.get("at") else requested_at

        if starts - ctx.anchor <= timedelta(hours=4) and starts > ctx.anchor and state not in ("filled",):
            shift.at_risk_notified_at = requested_at
            _activity(shift, requested_at, "Levv marked it At risk: it starts within 4 hours.", action="at_risk")

        if state == "new":
            pass
        elif state == "back":
            ShiftOffer.objects.create(shift=shift, worker=worker, kind=ShiftOffer.KIND_ONE, sent_by_user_id=scheduler.id if scheduler else None,
                                      sent_at=at - timedelta(minutes=10), answer_by=at + timedelta(minutes=20), answer=ShiftOffer.ANSWER_DECLINED, answered_at=at)
            shift.stage = Shift.STAGE_BACK_WITH_TEAM
            shift.stage_started_at = at
            shift.stage_note = f"{worker.full_name} declined at {_hhmm(at)}."
            shift.team_acted_at = at - timedelta(minutes=10)
            _activity(shift, at - timedelta(minutes=10), f"{scheduler.first_name} {scheduler.last_name} asked {worker.full_name}. 30 minutes to answer.", actor=scheduler, action="asked")
            _activity(shift, at, f"{worker.full_name} declined.", action="declined")
        elif state == "asked":
            deadline = ctx.at(spec["answer_by"])
            ShiftOffer.objects.create(shift=shift, worker=worker, kind=ShiftOffer.KIND_ONE, sent_by_user_id=scheduler.id, sent_at=at, answer_by=deadline)
            shift.stage = Shift.STAGE_ASKED_ONE
            shift.stage_started_at = at
            shift.stage_deadline = deadline
            shift.stage_note = f"{worker.full_name}, {worker.worker_type.name.lower()}. Asked by {scheduler.first_name} {scheduler.last_name} at {_hhmm(at)}."
            shift.team_acted_at = at
            _activity(shift, at, f"{scheduler.first_name} {scheduler.last_name} asked {worker.full_name}. 30 minutes to answer.", actor=scheduler, action="asked")
        elif state == "with_supplier":
            SupplierRequest.objects.create(shift=shift, supplier=supplier, sent_by_user_id=scheduler.id, sent_at=at, remind_at=at + timedelta(minutes=15))
            shift.stage = Shift.STAGE_WITH_SUPPLIER
            shift.stage_started_at = at
            shift.stage_deadline = at + timedelta(minutes=15)
            shift.stage_note = f"{supplier.name}. Sent by {scheduler.first_name} {scheduler.last_name} at {_hhmm(at)}."
            shift.team_acted_at = at
            _activity(shift, at, f"{scheduler.first_name} {scheduler.last_name} sent it to {supplier.name}.", actor=scheduler, action="sent_to_supplier")
        elif state == "filled":
            via = spec.get("via", "assigned")
            filled_at = ctx.at(spec["filled_at"]) if spec.get("filled_at") else at
            shift.status = Shift.STATUS_FILLED
            shift.stage = Shift.STAGE_DONE
            shift.filled_worker = worker
            shift.filled_at = filled_at
            shift.time_system_sent_at = filled_at
            shift.after_hours = spec.get("after_hours", False)
            if supplier:
                line = line_for(supplier, role, site, starts.date())
                shift.supplier, shift.agreement_line = supplier, line
                shift.rate = line.bill_rate if line else None
                shift.cost = (line.bill_rate * shift.hours).quantize(Decimal("0.01")) if line and line.bill_rate else None
                shift.filled_via = Shift.FILLED_SUPPLIER
                contact = _first_contact_label(supplier)
                shift.filled_by_label = contact
                request = SupplierRequest.objects.create(
                    shift=shift, supplier=supplier, sent_by_user_id=scheduler.id if scheduler else None, sent_at=at,
                    remind_at=at + timedelta(minutes=15), status=SupplierRequest.STATUS_FILLED, offered_worker=worker,
                    offered_by_label=contact, offered_at=filled_at,
                    checks=[{"key": k, "label": l, "passed": True} for k, l in (
                        ("cleared", "Cleared on the day of the shift"), ("holds_needs", "Holds what the shift needs on that day"),
                        ("not_booked", "Not booked at that time, through any supplier"), ("not_blocked", "Not blocked through another supplier"))],
                )
                if shift.after_hours:
                    _activity(shift, at, f"The {team_word} was closed. Levv sent it to {supplier.name}, the usual {term('supplier').lower()} for {site.name}.", action="sent_to_supplier")
                else:
                    _activity(shift, at, f"{scheduler.first_name} {scheduler.last_name} sent it to {supplier.name}.", actor=scheduler, action="sent_to_supplier")
                _activity(shift, filled_at, f"{contact.split(',')[0]} ({supplier.name}) offered {worker.full_name}. Levv checked: cleared, holds what the shift needs, not booked, not blocked. Filled.", action="supplier_offer")
            elif via == "assigned_from_yes":
                shift.filled_via = Shift.FILLED_FROM_YES
                shift.filled_by_label = f"{scheduler.first_name} {scheduler.last_name}"
                ShiftOffer.objects.create(shift=shift, worker=worker, kind=ShiftOffer.KIND_ALL, sent_by_user_id=scheduler.id, sent_at=at, answer_by=at + timedelta(hours=1), answer=ShiftOffer.ANSWER_ACCEPTED, answered_at=at + timedelta(minutes=12))
                _activity(shift, at, f"{scheduler.first_name} {scheduler.last_name} offered it to all staff who fit.", actor=scheduler, action="offered_all")
                _activity(shift, filled_at, f"{scheduler.first_name} {scheduler.last_name} assigned {worker.full_name}, who said yes.", actor=scheduler, action="assigned")
            else:
                shift.filled_via = Shift.FILLED_ACCEPTED if via == "accepted" else Shift.FILLED_ASSIGNED
                shift.filled_by_label = f"{scheduler.first_name} {scheduler.last_name}" if scheduler else worker.full_name
                verb = "accepted" if via == "accepted" else f"was assigned by {shift.filled_by_label}"
                _activity(shift, filled_at, f"{worker.full_name} {verb}. Filled.", actor=scheduler if via != "accepted" else None, action="assigned")
            ScheduleBlock.objects.create(worker=worker, starts_at=starts, ends_at=ends, hours=shift.hours, site=site, source=ScheduleBlock.SOURCE_LEVV, shift_id=shift.id)
        shift.save()
        _seed_notifications(ctx, shift, state, worker, supplier, requester, requested_at, at)

    for (year, number) in ctx.shift_numbers:
        reserve_number("SH", number, year=year)


def _note(user_ids, at, title, body, shift, event):
    from apps.notifications.models import Notification

    for user_id in user_ids:
        note = Notification.objects.create(
            user_id=user_id, title=title, body=body, link=f"/shifts/{shift.id}",
            record_type=shift._meta.label_lower, record_id=str(shift.pk), event=event,
        )
        Notification.objects.filter(pk=note.pk).update(created_at=at)


def _seed_notifications(ctx, shift, state, worker, supplier, requester, requested_at, at):
    """HOME-06: the bell holds what each person was told on the sample day.
    Only today's moves are loaded; older ones would be read already."""
    from apps.people.services import team_user_ids
    from apps.shifts.services import owner_team, when_label

    if requested_at < ctx.anchor - timedelta(hours=14):
        return
    team = team_user_ids(owner_team(shift))
    needs = ", ".join(n.name for n in shift.needs.all()).lower()
    _note(team, requested_at, f"New request: {shift.site.name}, {when_label(shift)}", f"Needs {needs}." if needs else "", shift, "shift.requested")
    if state == "back" and worker:
        _note(team, at, f"Back with you: {shift.site.name}, {when_label(shift)}", f"{worker.full_name} declined.", shift, "offer.declined")
    if state == "filled" and worker and requester:
        came = f" from {supplier.name}" if supplier else ""
        _note([requester.id], at, f"{worker.full_name} is coming: {shift.site.name}, {when_label(shift)}", f"{worker.full_name}{came} is coming.", shift, "shift.filled.requester")


def seed_worker_hours(ctx, data):
    """WKR-31. Own staff's hours so far in the pay period, as the time system
    would send them: the loaded schedule makes up what Levv-filled shifts do not."""
    period_start, period_end = facts.pay_period(ctx.anchor.date())
    zone = tenant_timezone()
    for spec in data.get("workers", []):
        if spec.get("supplier") or spec.get("hours_so_far") is None:
            continue
        worker = ctx.workers[spec.get("key") or f"{spec['first_name']} {spec['last_name']}"]
        target = Decimal(str(spec["hours_so_far"]))
        have = facts.hours_in_period(worker, ctx.anchor.date())
        missing = target - have
        day = period_start
        while missing > 0 and day <= period_end:
            if day not in (ctx.anchor.date(), ctx.anchor.date() + timedelta(days=1)):
                start = datetime(day.year, day.month, day.day, 7, 0, tzinfo=zone)
                hours = min(Decimal("8"), missing)
                end = start + timedelta(hours=float(hours))
                if not facts.busy_blocks(worker, start, end).exists():
                    ScheduleBlock.objects.create(worker=worker, starts_at=start, ends_at=end, hours=hours, source=ScheduleBlock.SOURCE_TIME_SYSTEM)
                    missing -= hours
            day += timedelta(days=1)
