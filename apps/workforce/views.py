from datetime import date

from django.contrib.auth import login
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Membership, SupplierContactAccess
from apps.accounts.password_policy import record_password_history, validate_password_policy
from apps.masterdata.models import RoleDefinition, Site, Supplier, SupplierAgreement, SupplierCoverage
from apps.notifications.services import notify
from apps.people.services import get_team, team_user_ids
from apps.policies.models import WorkflowRequirement
from apps.shifts import clock
from apps.shifts.match import supplier_workers
from apps.shifts.models import Shift, ShiftOffer
from apps.shifts.serializers import worker_offer, worker_shift
from apps.shifts.services import ShiftError, answer_offer, supplier_contact_ids, worker_cannot_make_it
from apps.tenancy.access import COMPANY_ONLY, SUPPLIER_ONLY, WORKER_ONLY, IsTenantViewer, viewer_for
from apps.tenancy.services import get_profile, local_now, policy, term
from apps.workforce import onboarding, serializers
from apps.workforce import services as facts
from apps.workforce.models import OnboardingTask, Worker, WorkerProof, WorkerType


def _denied(message="No access."):
    return Response({"detail": message}, status=status.HTTP_403_FORBIDDEN)


def _error(message):
    return Response({"detail": str(message)}, status=status.HTTP_400_BAD_REQUEST)


def _date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


class CompanyView(APIView):
    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY


# --- Company: the Workers page and record --------------------------------------------


def scoped_workers(viewer):
    workers = Worker.objects.select_related("worker_type", "supplier", "role", "home_site", "possible_duplicate_of")
    scope = viewer.scope("workers")
    if scope == "all":
        return workers
    if scope == "sites":
        return workers.filter(Q(home_site_id__in=viewer.site_ids) | Q(filled_shifts__site_id__in=viewer.site_ids)).distinct()
    return workers.none()


class WorkerListView(CompanyView):
    """WKR-24, WKR-06, SHF-05. One list, a tab for each type with its count."""

    def get(self, request):
        viewer = viewer_for(request)
        if not viewer.can("workers", "view"):
            return _denied()
        workers = scoped_workers(viewer)
        tabs = [{"key": "all", "name": "All", "count": workers.count()}]
        counts = dict(workers.values_list("worker_type__key").annotate(n=Count("id")))
        tabs += [{"key": t.key, "name": t.name, "count": counts.get(t.key, 0)} for t in WorkerType.objects.all()]
        params = request.query_params
        if params.get("type") and params["type"] != "all":
            workers = workers.filter(worker_type__key=params["type"])
        if params.get("supplier"):
            workers = workers.filter(Q(supplier_id=params["supplier"]) | Q(supplier_links__supplier_id=params["supplier"])).distinct()
        if params.get("site"):
            workers = workers.filter(home_site_id=params["site"])
        if params.get("clear"):
            workers = workers.filter(clear_status=params["clear"])
        if params.get("q"):
            q = params["q"].strip()
            workers = workers.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(number__icontains=q))
        rows = [serializers.worker_row(w, viewer) for w in workers]
        if params.get("qualification"):
            wanted = int(params["qualification"])
            rows = [r for r in rows if any(q["id"] == wanted and q["state"] == "held" for q in r["qualifications"])]
        if params.get("expires_soon"):
            notice = int(policy("clearance.expiry_notice_days"))
            today = local_now().date()
            rows = [r for r in rows if r["cleared_until"] and (r["cleared_until"] - today).days <= notice]
        return Response(
            {
                "tabs": tabs,
                "results": rows,
                "filters": {
                    "suppliers": [{"id": s.id, "name": s.name} for s in Supplier.objects.filter(shift_workers__isnull=False).distinct().order_by("name")],
                    "sites": [{"id": s.id, "name": s.name} for s in Site.objects.order_by("name")],
                    "qualifications": [{"id": r.id, "name": r.name} for r in WorkflowRequirement.objects.filter(is_qualification=True, is_active=True)],
                },
            }
        )


class WorkerDetailView(CompanyView):
    """WKR-12, WKR-13, WKR-33. One worker record."""

    def get(self, request, pk):
        viewer = viewer_for(request)
        worker = scoped_workers(viewer).filter(pk=pk).first() if viewer.can("workers", "view") else None
        if worker is None:
            return _denied()
        data = serializers.worker_detail(worker, viewer)
        final_team = get_team(policy("clearance.final_yes_team"))
        data["can"] = {
            "final_yes": worker.onboarding_stage == Worker.STAGE_FINAL_YES and request.user.id in team_user_ids(final_team),
            "record_concern": not worker.is_own_staff and viewer.can("workers", "change"),
            "orient": viewer.can("workers", "change"),
        }
        return Response(data)

    def post(self, request, pk, action):
        viewer = viewer_for(request)
        worker = scoped_workers(viewer).filter(pk=pk).first() if viewer.can("workers", "view") else None
        if worker is None:
            return _denied()
        data = request.data
        try:
            if action in ("final-yes", "send-back"):
                if request.user.id not in team_user_ids(get_team(policy("clearance.final_yes_team"))):
                    return _denied("Only the team the company names gives the final yes.")
                if action == "final-yes":
                    onboarding.final_yes(worker, request.user)
                else:
                    onboarding.final_send_back(worker, request.user, (data.get("reason") or "").strip())
            elif action == "concern":
                if not viewer.can("workers", "change"):
                    return _denied()
                onboarding.record_concern(
                    worker,
                    by_user=request.user,
                    occurred_on=_date(data.get("occurred_on")) or local_now().date(),
                    what_happened=(data.get("what_happened") or "").strip() or "Not given",
                    serious=bool(data.get("serious")),
                    site=Site.objects.filter(pk=data.get("site_id")).first(),
                )
            elif action == "orient":
                if not viewer.can("workers", "change"):
                    return _denied()
                from apps.audit.services import record_activity
                from apps.workforce.models import SiteKnowledge

                site = Site.objects.filter(pk=data.get("site_id")).first()
                if not site:
                    return _error("Pick a site.")
                when = _date(data.get("oriented_on")) or local_now().date()
                name = f"{request.user.first_name} {request.user.last_name}".strip()
                SiteKnowledge.objects.update_or_create(worker=worker, site=site, defaults={"oriented_on": when, "oriented_by_label": name})
                record_activity(worker, "oriented", f"{name} marked {worker.full_name} as oriented at {site.name}.", actor=request.user)
            else:
                return Response({"detail": "Unknown action."}, status=status.HTTP_404_NOT_FOUND)
        except onboarding.OnboardingError as exc:
            return _error(exc)
        worker.refresh_from_db()
        return self.get(request, pk)


# --- Company: supplier records with their agreement (SUPP-*) -----------------------------


def supplier_row(supplier):
    agreement = supplier.agreements.filter(status=SupplierAgreement.STATUS_PUBLISHED).order_by("-valid_from").first()
    return {
        "id": supplier.id,
        "number": supplier.supplier_code,
        "name": supplier.name,
        "type": supplier.get_supplier_type_display(),
        "supplies": f"{agreement.lines.count()} line{'s' if agreement.lines.count() != 1 else ''}" if agreement else "No agreement",
        "active_workers": supplier_workers(supplier).filter(clear_status=Worker.CLEAR_CLEARED).count(),
        "agreement_ends": agreement.valid_to if agreement else None,
        "owner": supplier.owner_name,
        "status": supplier.status,
        "status_label": supplier.get_status_display(),
    }


class SupplierRecordListView(CompanyView):
    def get(self, request):
        viewer = viewer_for(request)
        if not viewer.can("suppliers", "view"):
            return _denied()
        suppliers = Supplier.objects.filter(supplier_type__in=[Supplier.TYPE_STAFFING, Supplier.TYPE_BOTH]).order_by("name")
        return Response({"results": [supplier_row(s) for s in suppliers]})


class SupplierRecordDetailView(CompanyView):
    def get(self, request, pk):
        viewer = viewer_for(request)
        supplier = Supplier.objects.filter(pk=pk).first() if viewer.can("suppliers", "view") else None
        if supplier is None:
            return _denied()
        rates = viewer.sees("rates")
        agreements = []
        for agreement in supplier.agreements.order_by("-valid_from"):
            lines = []
            for line in agreement.lines.select_related("role", "site"):
                ranks = SupplierCoverage.objects.filter(supplier=supplier, role=line.role, is_active=True).select_related("site")
                if line.site_id:
                    ranks = ranks.filter(site=line.site)
                lines.append(
                    {
                        "role": line.role.name,
                        "where": line.where_label,
                        "rate": float(line.bill_rate) if rates and line.bill_rate is not None else None,
                        "no_rate": line.bill_rate is None,
                        "overtime_multiple": float(line.overtime_multiple) if rates else None,
                        "site_order": [{"site": c.site.name, "rank": c.rank} for c in ranks.order_by("site__name") if c.rank],
                    }
                )
            agreements.append(
                {
                    "number": agreement.number,
                    "name": agreement.name,
                    "valid_from": agreement.valid_from,
                    "valid_to": agreement.valid_to,
                    "currency": agreement.currency,
                    "file_name": agreement.file_name,
                    "status": agreement.status,
                    "status_label": agreement.get_status_display(),
                    "lines": lines,
                }
            )
        contacts = []
        for membership in Membership.objects.filter(tenant_id=connection.tenant.id, role=Membership.ROLE_SUPPLIER, supplier_id=supplier.id).select_related("user"):
            access = SupplierContactAccess.objects.filter(membership=membership).first()
            contacts.append(
                {
                    "name": f"{membership.user.first_name} {membership.user.last_name}".strip(),
                    "title": membership.user.title,
                    "email": membership.user.email,
                    "status": membership.get_status_display(),
                    "access": access.contact_access if access and hasattr(access, "contact_access") else ["shifts", "invoices"],
                    "last_sign_in": membership.user.last_login,
                }
            )
        workers = supplier_workers(supplier).select_related("worker_type", "supplier", "role", "home_site")
        data = supplier_row(supplier)
        data.update(
            {
                "legal_name": supplier.legal_name,
                "vendor_reference": supplier.source_identifier,
                "licence_number": supplier.licence_number,
                "licence_valid_until": supplier.licence_valid_until,
                "insurance_valid_until": supplier.insurance_valid_until,
                "after_hours_phone": supplier.after_hours_phone,
                "payment_terms_days": supplier.payment_terms_days,
                "invoice_frequency": supplier.get_invoice_frequency_display(),
                "invoice_creator": supplier.get_invoice_creator_display(),
                "flags": ["No payment terms"] if not supplier.payment_terms_days else [],
                "agreements": agreements,
                "contacts": contacts,
                "workers": [serializers.worker_row(w, viewer) for w in workers],
            }
        )
        return Response(data)


# --- The supplier's own people (SHF-02, SHF-43, ONB-19) ---------------------------------


class SupplierView(APIView):
    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = SUPPLIER_ONLY

    def supplier(self, request):
        return Supplier.objects.get(pk=viewer_for(request).supplier_id)


class SupplierPeopleView(SupplierView):
    def get(self, request):
        supplier = self.supplier(request)
        viewer = viewer_for(request)
        today = local_now().date()
        notice = int(policy("clearance.expiry_notice_days"))
        rows = []
        for worker in supplier_workers(supplier).select_related("worker_type", "supplier", "role", "home_site"):
            row = serializers.worker_row(worker, viewer)
            row["shifts_worked"] = Shift.objects.filter(filled_worker=worker, supplier=supplier, ends_at__lte=timezone.now()).count()
            row["expires_soon"] = bool(worker.cleared_until and (worker.cleared_until - today).days <= notice) or any(
                q["valid_until"] and (q["valid_until"] - today).days <= notice for q in row["qualifications"]
            )
            rows.append(row)
        rows.sort(key=lambda r: (not r["expires_soon"], r["name"]))
        return Response(
            {
                "results": rows,
                "roles": [{"id": r.id, "name": r.name} for r in RoleDefinition.objects.filter(is_active=True)],
            }
        )

    def post(self, request):
        """Add and invite (SHF-02). No documents: they upload their own."""
        supplier = self.supplier(request)
        data = request.data
        required = ["first_name", "last_name", "date_of_birth", "email", "mobile"]
        missing = [f for f in required if not (data.get(f) or "").strip()]
        if missing:
            return _error("Fill in " + ", ".join(m.replace("_", " ") for m in missing) + ".")
        dob = _date(data.get("date_of_birth"))
        if not dob:
            return _error("Give the date of birth as YYYY-MM-DD.")
        result = onboarding.add_and_invite(
            supplier=supplier,
            by_user=request.user,
            first_name=data["first_name"],
            last_name=data["last_name"],
            middle_name=data.get("middle_name") or "",
            date_of_birth=dob,
            email=data["email"],
            mobile=data["mobile"],
            role=RoleDefinition.objects.filter(pk=data.get("role_id")).first(),
            supplier_ref=(data.get("supplier_ref") or "").strip(),
            invite_base_url=f"{request.scheme}://{request.get_host()}",
        )
        body = {"result": result["result"], "message": result["message"]}
        if result["worker"]:
            body["worker_id"] = result["worker"].id
        code = status.HTTP_201_CREATED if result["result"] == "invited" else status.HTTP_200_OK
        return Response(body, status=code)


class SupplierPersonView(SupplierView):
    def worker(self, request, pk):
        return supplier_workers(self.supplier(request)).filter(pk=pk).first()

    def get(self, request, pk):
        worker = self.worker(request, pk)
        if worker is None:
            return _denied()
        viewer = viewer_for(request)
        data = serializers.worker_detail(worker, viewer)
        data["proofs"] = serializers.proof_rows(worker, with_files=True)
        data["tasks"] = serializers.task_rows(worker)
        data.pop("activity", None)
        return Response(data)

    def post(self, request, pk, action):
        worker = self.worker(request, pk)
        if worker is None:
            return _denied()
        try:
            if action == "confirm":
                result = onboarding.supplier_confirm(worker, request.user)
                worker.refresh_from_db()
                data = self.get(request, pk).data
                data["result"] = {**result, "checks": serializers.visible_checks(result["checks"], viewer_for(request))}
                return Response(data)
            if action == "send-back-task":
                onboarding.supplier_send_back_task(worker, request.data.get("task_id"), (request.data.get("reason") or "").strip(), request.user)
            elif action == "confirm-proof":
                proof = worker.proofs.filter(pk=request.data.get("proof_id"), confirmed_at__isnull=True).first()
                if not proof:
                    return _error("Nothing to confirm.")
                proof.confirmed_at = timezone.now()
                proof.confirmed_by_label = f"{request.user.first_name} {request.user.last_name}, {worker.supplier.name}"
                proof.save(update_fields=["confirmed_at", "confirmed_by_label"])
                facts.refresh_cleared_until(worker)
            elif action == "resend-invite":
                onboarding.send_invite(worker, by_user=request.user, base_url=f"{request.scheme}://{request.get_host()}")
            else:
                return Response({"detail": "Unknown action."}, status=status.HTTP_404_NOT_FOUND)
        except onboarding.OnboardingError as exc:
            return _error(exc)
        return self.get(request, pk)


# --- The worker portal (ONB-03, WKR-34 to WKR-36, SHF-23, SHF-44, SHF-45) ------------------


class WorkerPortalView(APIView):
    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = WORKER_ONLY

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        clock.run_due()

    def worker(self, request):
        return Worker.objects.select_related("worker_type", "supplier", "role").get(pk=viewer_for(request).worker_id)


def portal_menu(worker):
    """ONB-03. The menu follows who the worker is."""
    if worker.status == Worker.STATUS_ONBOARDING:
        return ["onboarding", "details"]
    if worker.is_own_staff:
        return ["home", "offers", "shifts", "details"]
    return ["home", "shifts", "proofs", "details"]


class PortalMeView(WorkerPortalView):
    def get(self, request):
        worker = self.worker(request)
        now = timezone.now()
        profile = get_profile()
        offers = [
            worker_offer(o, now)
            for o in ShiftOffer.objects.filter(worker=worker, answer=ShiftOffer.ANSWER_PENDING, answer_by__gt=now, shift__status=Shift.STATUS_OPEN).select_related("shift__site", "shift__role")
        ]
        recent = [
            worker_offer(o, now)
            for o in ShiftOffer.objects.filter(worker=worker).exclude(answer=ShiftOffer.ANSWER_PENDING).select_related("shift__site", "shift__role").order_by("-answered_at")[:3]
        ]
        next_shift = Shift.objects.filter(filled_worker=worker, status=Shift.STATUS_FILLED, starts_at__gt=now).order_by("starts_at").first()
        expiring = [p for p in serializers.proof_rows(worker) if p["expires_soon"] or p["state"] == "expired"] if not worker.is_own_staff else []
        return Response(
            {
                "worker": {
                    "id": worker.id,
                    "number": worker.number,
                    "first_name": worker.first_name,
                    "name": worker.full_name,
                    "type": worker.worker_type.name,
                    "own_staff": worker.is_own_staff,
                    "works_for": serializers.works_for(worker),
                    "status": worker.status,
                    "clear_status": worker.clear_status or None,
                    "clear_label": serializers.clear_label(worker),
                    "cleared_until": worker.cleared_until,
                    "onboarding_stage": worker.onboarding_stage,
                },
                "company": profile.display_name if profile else connection.tenant.name,
                "menu": portal_menu(worker),
                "offers": offers,
                "recent_answers": recent,
                "next_shift": worker_shift(next_shift, now) if next_shift else None,
                "expiring": expiring,
                "tasks": onboarding.progress(worker) if worker.status == Worker.STATUS_ONBOARDING else None,
            }
        )


class PortalOffersView(WorkerPortalView):
    def get(self, request):
        worker = self.worker(request)
        now = timezone.now()
        offers = ShiftOffer.objects.filter(worker=worker).select_related("shift__site", "shift__role").order_by("-sent_at")
        return Response({"results": [worker_offer(o, now) for o in offers]})

    def post(self, request, pk):
        worker = self.worker(request)
        offer = ShiftOffer.objects.filter(pk=pk, worker=worker).select_related("shift").first()
        if offer is None:
            return _denied()
        result = answer_offer(offer, bool(request.data.get("accept")))
        offer.refresh_from_db()
        return Response({**result, "offer": worker_offer(offer, timezone.now())})


class PortalShiftsView(WorkerPortalView):
    def get(self, request):
        worker = self.worker(request)
        now = timezone.now()
        shifts = Shift.objects.filter(filled_worker=worker).exclude(status=Shift.STATUS_CANCELLED).select_related("site", "role", "supplier")
        rows = [worker_shift(s, now) for s in shifts.order_by("starts_at")]
        return Response({"coming": [r for r in rows if not r["past"]], "past": list(reversed([r for r in rows if r["past"]]))[:30]})

    def post(self, request, pk):
        worker = self.worker(request)
        shift = Shift.objects.filter(pk=pk, filled_worker=worker).first()
        if shift is None:
            return _denied()
        try:
            result = worker_cannot_make_it(shift, worker, (request.data.get("reason") or "").strip() or "Not given")
        except ShiftError as exc:
            return _error(exc)
        return Response(result)


class PortalProofsView(WorkerPortalView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        worker = self.worker(request)
        return Response(
            {
                "results": serializers.proof_rows(worker, with_files=True),
                "can_upload": [{"id": r.id, "name": r.name, "expires": r.expires} for r in WorkflowRequirement.objects.filter(is_active=True, kind=WorkflowRequirement.KIND_DOCUMENT, is_qualification=False)]
                + [{"id": r.id, "name": r.name, "expires": r.expires} for r in WorkflowRequirement.objects.filter(is_active=True, is_qualification=True)],
            }
        )

    def post(self, request):
        """WKR-35. A renewed proof, which the supplier then confirms."""
        worker = self.worker(request)
        requirement = WorkflowRequirement.objects.filter(pk=request.data.get("requirement_id")).first()
        try:
            onboarding.upload_proof(
                worker,
                None,
                requirement=requirement,
                file=request.FILES.get("file"),
                valid_until=_date(request.data.get("valid_until")),
                uploaded_by=request.user,
            )
        except onboarding.OnboardingError as exc:
            return _error(exc)
        return self.get(request)


class PortalDetailsView(WorkerPortalView):
    CONTACT_FIELDS = ("email", "mobile", "address", "emergency_contact")

    def payload(self, worker):
        return {
            "number": worker.number,
            "first_name": worker.first_name,
            "last_name": worker.last_name,
            "date_of_birth": worker.date_of_birth,
            "email": worker.email,
            "mobile": worker.mobile,
            "address": worker.address,
            "emergency_contact": worker.emergency_contact,
            "works_for": serializers.works_for(worker),
        }

    def get(self, request):
        return Response(self.payload(self.worker(request)))

    def patch(self, request):
        """WKR-36. Contact fields change at once; a change to the name or the date
        of birth goes to the supplier (or the company, for own staff) to confirm."""
        from apps.audit.services import record_activity

        worker = self.worker(request)
        changed = []
        for field in self.CONTACT_FIELDS:
            if field in request.data and request.data[field] != getattr(worker, field):
                setattr(worker, field, (request.data[field] or "").strip())
                changed.append(field)
        worker.save()
        if changed:
            record_activity(worker, "details_changed", f"{worker.full_name} changed: {', '.join(changed)}.", actor=request.user)
        asked = {f: request.data[f] for f in ("first_name", "last_name", "date_of_birth") if request.data.get(f) and str(request.data[f]) != str(getattr(worker, f))}
        if asked:
            who = supplier_contact_ids(worker.supplier_id) if worker.supplier_id else team_user_ids(get_team(policy("routing.owner_team")))
            notify(
                who,
                title=f"Change to confirm: {worker.full_name}",
                body="; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in asked.items()),
                link=f"/supplier/people/{worker.id}" if worker.supplier_id else f"/workers/{worker.id}",
                record=worker,
                event="worker.change_requested",
            )
        data = self.payload(worker)
        data["sent_to_confirm"] = list(asked)
        return Response(data)


class PortalOnboardingView(WorkerPortalView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        worker = self.worker(request)
        return Response(
            {
                "stage": worker.onboarding_stage,
                "stage_label": serializers.stage_label(worker),
                "note": worker.onboarding_note,
                "progress": onboarding.progress(worker),
                "tasks": serializers.task_rows(worker),
                "supplier": worker.supplier.name if worker.supplier_id else "",
                "can_send": worker.onboarding_stage in (Worker.STAGE_INVITED, Worker.STAGE_TASKS),
            }
        )

    def post(self, request, pk=None):
        worker = self.worker(request)
        try:
            if pk is None:
                onboarding.submit_tasks(worker, request.user)
            else:
                task = OnboardingTask.objects.filter(worker=worker, pk=pk).select_related("requirement").first()
                if task is None:
                    return _denied()
                kind = task.requirement.kind
                if kind == WorkflowRequirement.KIND_DETAILS:
                    onboarding.confirm_details(worker, task.id, request.data)
                elif kind == WorkflowRequirement.KIND_AGREEMENT:
                    onboarding.accept_agreement(worker, task.id, request.user)
                else:
                    requirement = task.requirement
                    if kind == WorkflowRequirement.KIND_CERTIFICATES:
                        requirement = WorkflowRequirement.objects.filter(pk=request.data.get("requirement_id"), is_qualification=True).first()
                    onboarding.upload_proof(
                        worker,
                        task.id,
                        requirement=requirement,
                        file=request.FILES.get("file"),
                        valid_until=_date(request.data.get("valid_until")),
                        issued_on=_date(request.data.get("issued_on")),
                        uploaded_by=request.user,
                    )
        except onboarding.OnboardingError as exc:
            return _error(exc)
        return self.get(request)


class PortalJoinView(APIView):
    """ONB-16. From the invite link: confirm the date of birth, make a sign-in."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token):
        invite, worker = onboarding.invite_for(token)
        if not invite or not worker:
            return Response({"valid": False, "detail": "This link is not valid."}, status=status.HTTP_404_NOT_FOUND)
        profile = get_profile()
        return Response(
            {
                "valid": invite.status == invite.STATUS_PENDING and not invite.locked_at and invite.expires_at > timezone.now(),
                "locked": bool(invite.locked_at),
                "first_name": worker.first_name,
                "email": worker.email,
                "company": profile.display_name if profile else connection.tenant.name,
                "supplier": worker.supplier.name if worker.supplier_id else "",
            }
        )

    def post(self, request, token):
        password = request.data.get("password") or ""
        dob = _date(request.data.get("date_of_birth"))
        if not dob:
            return _error("Give your date of birth.")
        try:
            validate_password_policy(password, connection.tenant)
        except ValidationError as exc:
            return _error(" ".join(exc.messages))
        try:
            user, worker = onboarding.accept_invite(token, date_of_birth=dob, password=password)
        except onboarding.OnboardingError as exc:
            return _error(exc)
        record_password_history(user, connection.tenant)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return Response({"detail": "ok", "redirect_to": "/worker"})
