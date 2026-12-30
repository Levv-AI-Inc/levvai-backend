"""Clearing a supplier's new worker (SHF-02, WKR-30, ONB-02 to ONB-21, LIFE-68,
LIFE-69): the supplier adds and invites them, they do their tasks in the worker
portal, the supplier confirms, Levv checks, and the company gives the final
yes where that step is on.
"""

from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import User, WorkerEngagement, WorkerInvite, WorkerProfile
from apps.audit.services import record_activity
from apps.notifications.services import notify
from apps.people.services import get_team, team_user_ids
from apps.policies.models import WorkflowRequirement
from apps.shifts.services import supplier_contact_ids
from apps.tenancy.services import get_profile, local_now, next_number, policy, term
from apps.workforce import services as facts
from apps.workforce.models import OnboardingTask, PerformanceConcern, Worker, WorkerProof, WorkerSupplierLink, WorkerType

NOT_CLEARED_MESSAGE = "This person is not cleared to work here."


class OnboardingError(Exception):
    pass


def _company():
    profile = get_profile()
    return profile.display_name if profile else connection.tenant.name


def _name(user):
    return (f"{user.first_name} {user.last_name}".strip() or user.email) if user else "Levv"


def _final_team():
    return get_team(policy("clearance.final_yes_team"))


def supplier_worker_type():
    return WorkerType.objects.filter(is_own_staff=False).order_by("sort_order").first()


# --- The supplier adds a person (SHF-02, WKR-30) ----------------------------------


@transaction.atomic
def add_and_invite(*, supplier, by_user, first_name, last_name, date_of_birth, email, mobile, role=None, supplier_ref="",
                   middle_name="", now=None, invite_base_url=""):
    """Returns {"result": "invited" | "joined" | "blocked", "worker": Worker | None, "message": str}."""
    now = now or timezone.now()
    sure, likely = facts.find_matches(first_name, last_name, date_of_birth, mobile)
    blocked = [w for w in sure + likely if facts.is_blocked(w)]
    if blocked:
        # Nothing is sent, and the supplier is never told why (WKR-30, O8).
        for worker in blocked:
            record_activity(
                worker,
                "blocked_add",
                f"{supplier.name} tried to add this person. Stopped: not cleared. Nothing was sent.",
                actor=by_user,
            )
            notify(
                team_user_ids(_final_team()),
                title=f"Blocked worker stopped: {worker.full_name}",
                body=f"{supplier.name} tried to add {worker.full_name}, who is not cleared. No invite was sent.",
                link=f"/workers/{worker.id}",
                record=worker,
                event="worker.blocked_add",
            )
        return {"result": "blocked", "worker": None, "message": NOT_CLEARED_MESSAGE}

    if sure:
        # One person keeps one record, one number and one clear-to-work answer.
        worker = sure[0]
        WorkerSupplierLink.objects.get_or_create(
            worker=worker, supplier=supplier, defaults={"supplier_ref": supplier_ref, "added_by_user_id": by_user.id}
        )
        record_activity(worker, "joined_supplier", f"{supplier.name} added this person too. Matched to the existing record.", actor=by_user)
        return {"result": "joined", "worker": worker, "message": f"{worker.full_name} is already known to {_company()}. Added to your people."}

    worker = Worker.objects.create(
        number=next_number("WK", width=5),
        first_name=first_name.strip(),
        middle_name=middle_name.strip(),
        last_name=last_name.strip(),
        date_of_birth=date_of_birth,
        email=email.strip().lower(),
        mobile=mobile.strip(),
        worker_type=supplier_worker_type(),
        supplier=supplier,
        supplier_ref=supplier_ref,
        role=role,
        status=Worker.STATUS_ONBOARDING,
        clear_status=Worker.CLEAR_ONBOARDING,
        clear_status_at=now,
        onboarding_stage=Worker.STAGE_INVITED,
        possible_duplicate_of=likely[0] if likely else None,
        source="supplier",
        added_by_user_id=by_user.id,
    )
    WorkerSupplierLink.objects.create(worker=worker, supplier=supplier, supplier_ref=supplier_ref, added_by_user_id=by_user.id)
    record_activity(worker, "added", f"{_name(by_user)} ({supplier.name}) added and invited this person.", actor=by_user)
    if likely:
        notify(
            team_user_ids(_final_team()),
            title=f"Possible same person: {worker.full_name}",
            body=f"{supplier.name} added {worker.full_name}, who looks like {likely[0].full_name} ({likely[0].number}). Please confirm.",
            link=f"/workers/{worker.id}",
            record=worker,
            event="worker.likely_match",
        )
    create_tasks(worker)
    invite = send_invite(worker, by_user=by_user, base_url=invite_base_url)
    return {"result": "invited", "worker": worker, "invite": invite, "message": f"{worker.full_name} is invited. They will do their tasks in the worker portal."}


def create_tasks(worker):
    """ONB-17. The list comes from what their type needs, in the requirement library."""
    for requirement in WorkflowRequirement.objects.filter(is_active=True).order_by("sort_order", "id"):
        if worker.worker_type.key in (requirement.task_for_worker_types or []):
            OnboardingTask.objects.get_or_create(worker=worker, requirement=requirement)


def send_invite(worker, *, by_user=None, base_url=""):
    """ONB-02. A one-time link to the worker portal, by email. No money."""
    invite = WorkerInvite.objects.create(
        worker_profile=_placeholder_profile(worker),
        tenant=connection.tenant,
        worker_record_id=worker.id,
        email=worker.email,
        invited_by=by_user,
        expires_at=timezone.now() + timedelta(days=7),
    )
    link = f"{base_url}/worker/join/{invite.token}"
    supplier = worker.supplier.name if worker.supplier_id else _company()
    notify(
        emails=[worker.email],
        title=f"{supplier} invites you to work with {_company()}",
        body=(
            f"Hello {worker.first_name},\n\n{supplier} has added you to work shifts with {_company()}. "
            f"Open this link, confirm your date of birth and make your sign-in. Then do your {term('onboarding').lower()} "
            f"tasks in the {term('worker_portal').lower()}.\n\n{link}"
        ),
        record=worker,
        event="worker.invited",
    )
    record_activity(worker, "invited", "Levv sent the invite to the worker portal by email.")
    return invite


def _placeholder_profile(worker):
    """Invites hang off a worker profile in the shared schema. Before they
    sign up the profile belongs to an inactive user named after their email."""
    user, _ = User.objects.get_or_create(
        username=f"worker:{worker.email}",
        defaults={"email": worker.email, "first_name": worker.first_name, "last_name": worker.last_name, "is_active": False},
    )
    profile, _ = WorkerProfile.objects.get_or_create(user=user)
    return profile


# --- The worker signs up (ONB-16) ---------------------------------------------------


def invite_for(token):
    invite = WorkerInvite.objects.filter(token=token, tenant=connection.tenant, worker_record_id__isnull=False).first()
    if not invite:
        return None, None
    return invite, Worker.objects.filter(pk=invite.worker_record_id).first()


@transaction.atomic
def accept_invite(token, *, date_of_birth, password, now=None):
    now = now or timezone.now()
    invite, worker = invite_for(token)
    if not invite or not worker:
        raise OnboardingError("This link is not valid.")
    if invite.locked_at:
        raise OnboardingError(f"This link is locked. Ask {worker.supplier.name if worker.supplier_id else _company()} for a new one.")
    if invite.status != WorkerInvite.STATUS_PENDING or invite.expires_at < now:
        raise OnboardingError("This link has been used or has expired.")
    if worker.date_of_birth != date_of_birth:
        invite.failed_attempts += 1
        if invite.failed_attempts >= int(policy("clearance.invite_max_attempts")):
            invite.locked_at = now
            if worker.supplier_id:
                notify(
                    supplier_contact_ids(worker.supplier_id),
                    title=f"Invite locked: {worker.full_name}",
                    body="Too many wrong dates of birth. Send a new invite from My people.",
                    link=f"/supplier/people/{worker.id}",
                    record=worker,
                    event="worker.invite_locked",
                )
        invite.save(update_fields=["failed_attempts", "locked_at"])
        raise OnboardingError("The date of birth does not match.")

    user = User.objects.filter(email__iexact=worker.email, is_active=True).exclude(username__startswith="worker:").first()
    if user is None:
        user = invite.worker_profile.user
        user.username = worker.email
        user.is_active = True
    user.password = make_password(password)
    user.first_name, user.last_name = worker.first_name, worker.last_name
    user.save()
    profile, _ = WorkerProfile.objects.get_or_create(user=user)
    WorkerEngagement.objects.get_or_create(
        worker_profile=profile,
        tenant=connection.tenant,
        engagement_type=WorkerEngagement.TYPE_SHIFT_COVER,
        worker_record_id=worker.id,
        defaults={
            "status": WorkerEngagement.STATUS_ACTIVE,
            "supplier_id": worker.supplier_id,
            "supplier_name": worker.supplier.name if worker.supplier_id else "",
            "client_name": _company(),
            "role_name": worker.role.name if worker.role_id else "",
            "activated_at": now,
        },
    )
    invite.status = WorkerInvite.STATUS_ACCEPTED
    invite.accepted_by = user
    invite.save()
    worker.user_id = user.id
    if worker.onboarding_stage == Worker.STAGE_INVITED:
        worker.onboarding_stage = Worker.STAGE_TASKS
    worker.save()
    record_activity(worker, "signed_up", f"{worker.full_name} confirmed their date of birth and made a sign-in.", actor=user)
    return user, worker


# --- Their tasks (ONB-17, ONB-18) -------------------------------------------------------


def _open_task(worker, task_id):
    task = OnboardingTask.objects.filter(worker=worker, pk=task_id).select_related("requirement").first()
    if not task:
        raise OnboardingError("No such task.")
    if worker.onboarding_stage not in (Worker.STAGE_INVITED, Worker.STAGE_TASKS) and task.status != OnboardingTask.STATUS_SENT_BACK:
        raise OnboardingError("Your tasks have been sent. Wait for the supplier.")
    return task


@transaction.atomic
def confirm_details(worker, task_id, details):
    task = _open_task(worker, task_id)
    for field in ("address", "emergency_contact", "mobile"):
        if details.get(field):
            setattr(worker, field, details[field].strip())
    worker.save()
    task.status, task.done_at, task.sent_back_reason = OnboardingTask.STATUS_DONE, timezone.now(), ""
    task.data = {**task.data, "confirmed": True}
    task.save()
    return task


@transaction.atomic
def upload_proof(worker, task_id, *, requirement=None, file=None, file_name="", valid_until=None, issued_on=None, uploaded_by=None):
    """ONB-18, WKR-35. Keeps the file, who uploaded it and when. A new upload
    replaces an unconfirmed one, and renews a confirmed one."""
    task = _open_task(worker, task_id) if task_id else None
    requirement = requirement or (task.requirement if task else None)
    if requirement is None or requirement.kind == WorkflowRequirement.KIND_AGREEMENT:
        raise OnboardingError("This task takes no document.")
    if requirement.expires and not valid_until:
        raise OnboardingError("Give the date it runs to.")
    if task and task.requirement.kind == WorkflowRequirement.KIND_CERTIFICATES and not requirement.is_qualification:
        raise OnboardingError("Pick one of the certificates on the list.")
    now = timezone.now()
    proof = WorkerProof.objects.create(
        worker=worker,
        requirement=requirement,
        file=file or "",
        file_name=file_name or (getattr(file, "name", "") if file else ""),
        issued_on=issued_on,
        valid_until=valid_until,
        source=WorkerProof.SOURCE_WORKER,
        uploaded_by_label=_name(uploaded_by) if uploaded_by else worker.full_name,
        uploaded_at=now,
    )
    for older in worker.proofs.filter(requirement=requirement, replaced_by__isnull=True).exclude(pk=proof.pk):
        older.replaced_by = proof
        older.save(update_fields=["replaced_by"])
    if task:
        task.status, task.done_at, task.sent_back_reason = OnboardingTask.STATUS_DONE, now, ""
        task.save()
    elif worker.supplier_id:
        # A renewal: the supplier confirms it (ONB-19, WKR-35).
        notify(
            supplier_contact_ids(worker.supplier_id),
            title=f"Proof to confirm: {worker.full_name}, {requirement.name}",
            body=f"Runs to {valid_until}." if valid_until else "",
            link=f"/supplier/people/{worker.id}",
            record=worker,
            event="proof.renewed",
        )
    record_activity(worker, "proof_uploaded", f"{proof.uploaded_by_label} uploaded {requirement.name}{f', valid until {valid_until}' if valid_until else ''}.", actor=uploaded_by)
    return proof


@transaction.atomic
def accept_agreement(worker, task_id, user=None):
    task = _open_task(worker, task_id)
    if task.requirement.kind != WorkflowRequirement.KIND_AGREEMENT:
        raise OnboardingError("This task is not an agreement.")
    now = timezone.now()
    task.status, task.done_at, task.sent_back_reason = OnboardingTask.STATUS_DONE, now, ""
    task.data = {**task.data, "accepted_at": now.isoformat()}
    task.save()
    WorkerProof.objects.create(
        worker=worker,
        requirement=task.requirement,
        source=WorkerProof.SOURCE_WORKER,
        uploaded_by_label=worker.full_name,
        uploaded_at=now,
        file_name="Accepted in the worker portal",
    )
    record_activity(worker, "agreement_accepted", f"{worker.full_name} accepted {task.requirement.name}.", actor=user)
    return task


def progress(worker):
    tasks = list(worker.onboarding_tasks.all())
    done = sum(1 for t in tasks if t.status == OnboardingTask.STATUS_DONE)
    return {"done": done, "total": len(tasks)}


@transaction.atomic
def submit_tasks(worker, user=None):
    """ONB-17: when every task is done they press Send; the supplier is told."""
    left = worker.onboarding_tasks.exclude(status=OnboardingTask.STATUS_DONE)
    if left.exists():
        raise OnboardingError("Finish every task first.")
    worker.onboarding_stage = Worker.STAGE_WITH_SUPPLIER
    worker.onboarding_submitted_at = timezone.now()
    worker.onboarding_note = ""
    worker.save()
    notify(
        supplier_contact_ids(worker.supplier_id),
        title=f"Ready to confirm: {worker.full_name}",
        body="Every task is done. Check what they sent and confirm it.",
        link=f"/supplier/people/{worker.id}",
        record=worker,
        event="onboarding.submitted",
    )
    record_activity(worker, "tasks_sent", f"{worker.full_name} sent their tasks to {worker.supplier.name}.", actor=user)
    return worker


# --- The supplier confirms, Levv checks, the company says yes (ONB-19, SHF-04, ONB-20) --


@transaction.atomic
def supplier_send_back_task(worker, task_id, reason, by_user):
    task = OnboardingTask.objects.filter(worker=worker, pk=task_id).select_related("requirement").first()
    if not task:
        raise OnboardingError("No such task.")
    if not reason:
        raise OnboardingError("Give a reason.")
    task.status, task.sent_back_reason = OnboardingTask.STATUS_SENT_BACK, reason
    task.save()
    for proof in worker.proofs.filter(requirement=task.requirement, replaced_by__isnull=True, confirmed_at__isnull=True):
        proof.sent_back_reason = reason
        proof.save(update_fields=["sent_back_reason"])
    worker.onboarding_stage = Worker.STAGE_TASKS
    worker.onboarding_note = f"{task.requirement.name} sent back: {reason}"
    worker.save()
    _tell_worker(worker, f"Please fix one task: {task.requirement.name}", f"{worker.supplier.name} sent it back: {reason}", "onboarding.task_sent_back")
    record_activity(worker, "task_sent_back", f"{_name(by_user)} sent back {task.requirement.name}: {reason}", actor=by_user)
    return task


def _tell_worker(worker, title, body, event):
    notify([worker.user_id] if worker.user_id else [], emails=[] if worker.user_id else [worker.email], title=title, body=body, link="/worker", record=worker, event=event)


def clearance_checks(worker, on_day=None):
    """SHF-04, WFL-44 "Clear-to-work check": each check with its result and date."""
    on_day = on_day or local_now().date()
    proofs = facts.current_proofs(worker)
    tasks = list(worker.onboarding_tasks.all())
    needed = list(WorkflowRequirement.objects.filter(needed_to_clear=True, is_active=True))
    held, missing = facts.holds_on(worker, [r.id for r in needed], on_day, proofs)
    checks = [
        {"key": "tasks", "label": "Every task is done", "passed": all(t.status == OnboardingTask.STATUS_DONE for t in tasks)},
        {
            "key": "supplier",
            "label": f"Confirmed by the {term('supplier').lower()}",
            "passed": bool(worker.supplier_confirmed_at),
            "date": worker.supplier_confirmed_at,
            "by": worker.supplier_confirmed_by_label,
        },
    ]
    for requirement in needed:
        proof = proofs.get(requirement.id)
        checks.append(
            {
                "key": f"proof:{requirement.code}",
                "label": f"{requirement.name}: held and in date",
                "passed": requirement.id in held,
                "date": proof.valid_until if proof else None,
            }
        )
    checks.append({"key": "not_blocked", "label": "Not blocked through any supplier", "passed": not facts.is_blocked(worker)})
    return checks


@transaction.atomic
def supplier_confirm(worker, by_user, now=None):
    """ONB-19 'Confirm and send', then Levv's own check runs at once."""
    now = now or timezone.now()
    if worker.onboarding_stage != Worker.STAGE_WITH_SUPPLIER:
        raise OnboardingError("Nothing is waiting for you to confirm.")
    label = f"{_name(by_user)}, {worker.supplier.name}"
    for task in worker.onboarding_tasks.all():
        task.supplier_checked_at = now
        task.save(update_fields=["supplier_checked_at"])
    for proof in worker.proofs.filter(replaced_by__isnull=True, confirmed_at__isnull=True, sent_back_reason=""):
        proof.confirmed_at = now
        proof.confirmed_by_label = label
        proof.save(update_fields=["confirmed_at", "confirmed_by_label"])
    worker.supplier_confirmed_at = now
    worker.supplier_confirmed_by_label = label
    worker.save()
    record_activity(worker, "supplier_confirmed", f"{label} checked each proof and confirmed.", actor=by_user)
    return run_clearance(worker, now)


def run_clearance(worker, now=None):
    now = now or timezone.now()
    checks = clearance_checks(worker)
    facts.refresh_cleared_until(worker)
    failed = [c for c in checks if not c["passed"]]
    if failed:
        worker.onboarding_stage = Worker.STAGE_WITH_SUPPLIER
        # The supplier reads this note: a block through another supplier is
        # never named (WKR-28), only that the person is not cleared.
        if any(c["key"] == "not_blocked" for c in failed):
            worker.onboarding_note = NOT_CLEARED_MESSAGE
        else:
            worker.onboarding_note = "Levv's check did not pass: " + "; ".join(c["label"].lower() for c in failed)
        worker.save()
        record_activity(worker, "check_failed", worker.onboarding_note)
        return {"passed": False, "checks": checks}
    record_activity(worker, "check_passed", "Levv's clear-to-work check passed.")
    if policy("clearance.final_yes_enabled"):
        worker.onboarding_stage = Worker.STAGE_FINAL_YES
        worker.onboarding_note = ""
        worker.save()
        notify(
            team_user_ids(_final_team()),
            title=f"Ready to clear: {worker.full_name}",
            body=f"{worker.supplier.name}'s new worker passed Levv's checks. Give the final yes.",
            link=f"/workers/{worker.id}",
            record=worker,
            event="onboarding.final_yes",
        )
        return {"passed": True, "checks": checks, "next": "final_yes"}
    set_cleared(worker, by_label="Levv", now=now)
    return {"passed": True, "checks": checks, "next": "cleared"}


@transaction.atomic
def final_yes(worker, by_user, now=None):
    if worker.onboarding_stage != Worker.STAGE_FINAL_YES:
        raise OnboardingError("This worker is not waiting for the final yes.")
    if not run_clearance_ok(worker):
        raise OnboardingError("Levv's checks no longer pass. Send it back to the supplier.")
    return set_cleared(worker, by_label=_name(by_user), by_user=by_user, now=now)


def run_clearance_ok(worker):
    return all(c["passed"] for c in clearance_checks(worker))


@transaction.atomic
def final_send_back(worker, by_user, reason):
    if worker.onboarding_stage != Worker.STAGE_FINAL_YES:
        raise OnboardingError("This worker is not waiting for the final yes.")
    if not reason:
        raise OnboardingError("Give a reason.")
    worker.onboarding_stage = Worker.STAGE_WITH_SUPPLIER
    worker.supplier_confirmed_at = None
    worker.onboarding_note = f"Sent back by {_company()}: {reason}"
    worker.save()
    notify(
        supplier_contact_ids(worker.supplier_id),
        title=f"Sent back: {worker.full_name}",
        body=reason,
        link=f"/supplier/people/{worker.id}",
        record=worker,
        event="onboarding.sent_back",
    )
    record_activity(worker, "sent_back", f"{_name(by_user)} sent it back to {worker.supplier.name}: {reason}", actor=by_user)
    return worker


def set_cleared(worker, *, by_label, by_user=None, now=None):
    """LIFE-69 end, ONB-21, INT-25."""
    now = now or timezone.now()
    worker.clear_status = Worker.CLEAR_CLEARED
    worker.clear_status_at = now
    worker.clear_reason = ""
    worker.cleared_by_label = by_label
    worker.status = Worker.STATUS_ACTIVE
    worker.onboarding_stage = Worker.STAGE_DONE
    worker.onboarding_note = ""
    # STAGED: INT-25. "Sent to the HR system" with a sample reference; nothing is sent.
    worker.hr_sent_at = now
    worker.hr_reference = worker.hr_reference or f"HR-{worker.number.split('-')[-1]}"
    worker.save()
    facts.refresh_cleared_until(worker)
    record_activity(worker, "cleared", f"{by_label} cleared {worker.full_name} to work. Cleared until {worker.cleared_until}.", actor=by_user, actor_label=by_label if not by_user else "")
    record_activity(worker, "hr_sent", f"Levv marked the person as sent to the HR system, reference {worker.hr_reference} (staged: nothing is sent yet).")
    _tell_worker(worker, f"You are cleared to work with {_company()}", "Your shifts will show in the worker portal.", "worker.cleared")
    notify(
        supplier_contact_ids(worker.supplier_id),
        title=f"Cleared: {worker.full_name}",
        body="You can offer them for shifts from now.",
        link=f"/supplier/people/{worker.id}",
        record=worker,
        event="worker.cleared.supplier",
    )
    return worker


# --- Concerns and Not cleared (WKR-29, LIFE-68) --------------------------------------


@transaction.atomic
def record_concern(worker, *, by_user, occurred_on, what_happened, serious=False, site=None, now=None):
    from apps.shifts.models import Shift

    now = now or timezone.now()
    if worker.is_own_staff:
        raise OnboardingError("Concerns are recorded for a supplier's workers.")
    PerformanceConcern.objects.create(
        worker=worker,
        occurred_on=occurred_on,
        site=site,
        what_happened=what_happened,
        serious=serious,
        supplier=worker.supplier,
        recorded_by_user_id=by_user.id,
        recorded_by_label=_name(by_user),
    )
    record_activity(worker, "concern", f"{_name(by_user)} recorded a {'serious ' if serious else ''}concern.", actor=by_user)
    concerns = worker.concerns.all()
    serious_count = concerns.filter(serious=True).count()
    limit, serious_limit = int(policy("clearance.concern_limit")), int(policy("clearance.serious_concern_limit"))
    if worker.clear_status != Worker.CLEAR_NOT_CLEARED and (concerns.count() >= limit or serious_count >= serious_limit):
        worker.clear_status = Worker.CLEAR_NOT_CLEARED
        worker.clear_status_at = now
        worker.clear_reason = f"{concerns.count()} concerns ({serious_count} serious)"
        worker.save()
        booked = Shift.objects.filter(filled_worker=worker, status=Shift.STATUS_FILLED, starts_at__gt=now)
        record_activity(worker, "not_cleared", f"Not cleared through every {term('supplier').lower()}: {worker.clear_reason}.")
        team = team_user_ids(_final_team())
        notify(
            team,
            title=f"Not cleared: {worker.full_name}",
            body=f"{worker.clear_reason}. Booked on {booked.count()} coming shifts.",
            link=f"/workers/{worker.id}",
            record=worker,
            event="worker.not_cleared",
        )
        for link in worker.supplier_links.select_related("supplier"):
            notify(supplier_contact_ids(link.supplier_id), title=f"Not cleared: {worker.full_name}", body=NOT_CLEARED_MESSAGE, link="/supplier/people", record=worker, event="worker.not_cleared.supplier")
    return worker
