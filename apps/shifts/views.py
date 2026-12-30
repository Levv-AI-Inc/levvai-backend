import csv
from datetime import date, datetime, time, timedelta

from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.masterdata.models import RoleDefinition, Site, Supplier
from apps.people.services import get_team, primary_site_id, team_is_open
from apps.policies.models import WorkflowRequirement
from apps.shifts import clock, serializers, services
from apps.shifts.match import supplier_workers
from apps.shifts.models import Shift, ShiftOffer, SiteProfile, SupplierRequest
from apps.tenancy.access import COMPANY_ONLY, SUPPLIER_ONLY, IsTenantViewer, viewer_for
from apps.tenancy.services import local_now, module_enabled, policy, tenant_timezone
from apps.workforce.models import Worker


def _denied(message="No access."):
    return Response({"detail": message}, status=status.HTTP_403_FORBIDDEN)


def _error(exc):
    return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


def scoped_shifts(viewer):
    """SHF-08. All, or the sites a supervisor covers. Decided here, not on screen."""
    shifts = Shift.objects.select_related("site", "role", "filled_worker__worker_type", "supplier").prefetch_related("needs")
    scope = viewer.scope("shifts")
    if scope == "all":
        return shifts
    if scope == "sites":
        return shifts.filter(site_id__in=viewer.site_ids)
    if scope == "own":
        return shifts.filter(requested_by_user_id=viewer.user.id)
    return shifts.none()


class ShiftModuleMixin:
    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        clock.run_due()

    def check_module(self):
        return module_enabled("shift_cover")


class ShiftListView(ShiftModuleMixin, APIView):
    """SHF-06, SHF-18. The Shifts page: counts, the shifts that need someone,
    the filled ones, the overnight strip and Nova's line."""

    def get(self, request):
        viewer = viewer_for(request)
        if not self.check_module() or not viewer.can("shifts", "view"):
            return _denied()
        now = timezone.now()
        shifts = scoped_shifts(viewer)
        params = request.query_params
        if params.get("site"):
            shifts = shifts.filter(site_id=params["site"])
        if params.get("role"):
            shifts = shifts.filter(role_id=params["role"])
        if params.get("supplier"):
            shifts = shifts.filter(supplier_id=params["supplier"])
        if params.get("status"):
            shifts = shifts.filter(status=params["status"])
        if params.get("q"):
            q = params["q"].strip()
            shifts = shifts.filter(Q(number__icontains=q) | Q(site__name__icontains=q) | Q(filled_worker__last_name__icontains=q))

        today = local_now(now).date()
        zone = tenant_timezone()
        day_start = datetime.combine(today, time.min, tzinfo=zone)
        open_shifts = list(shifts.filter(status=Shift.STATUS_OPEN))
        summaries = {s.id: serializers.shift_summary(s, viewer, now) for s in open_shifts}

        def needs_you(s):
            key = summaries[s.id]["stand"]["key"]
            return key in ("new", "with_team", "back") or summaries[s.id]["next_action"] == "see_answers"

        open_sorted = sorted(open_shifts, key=lambda s: (not needs_you(s), s.starts_at))
        filled_today = list(
            shifts.filter(status__in=[Shift.STATUS_FILLED, Shift.STATUS_WORKED], starts_at__gte=day_start, starts_at__lt=day_start + timedelta(days=1)).order_by("starts_at")
        )
        counts = {
            "needs_you": sum(1 for s in open_shifts if needs_you(s)),
            "waiting": sum(1 for s in open_shifts if summaries[s.id]["stand"]["key"] in ("asked", "offered_all") and summaries[s.id]["next_action"] != "see_answers"),
            "with_supplier": sum(1 for s in open_shifts if s.stage == Shift.STAGE_WITH_SUPPLIER),
            "at_risk": sum(1 for s in open_shifts if services.is_at_risk(s, now)),
            "filled_today": len(filled_today),
            "open": len(open_shifts),
        }
        payload = {
            "counts": counts,
            "needs_someone": [summaries[s.id] for s in open_sorted],
            "filled_today": [serializers.shift_summary(s, viewer, now) for s in filled_today],
            "coming": [
                serializers.shift_summary(s, viewer, now)
                for s in shifts.filter(status=Shift.STATUS_FILLED, starts_at__gte=day_start + timedelta(days=1)).order_by("starts_at")[:30]
            ],
            "overnight": overnight_strip(shifts, now) if viewer.can("shifts", "decide") else None,
            "nova": nova_line(open_shifts, now) if viewer.can("shifts", "decide") else "",
            "can_request": viewer.can("shifts", "create"),
            "now": now,
        }
        if viewer.scope("shifts") == "sites":
            payload["recent"] = [
                serializers.shift_summary(s, viewer, now)
                for s in shifts.exclude(status=Shift.STATUS_OPEN).order_by("-starts_at")[:20]
            ]
        return Response(payload)

    def post(self, request):
        return ShiftCreateView.post(self, request)


def overnight_strip(shifts, now):
    """SHF-41, SHF-18. What came in while the team was closed."""
    team = get_team(policy("routing.owner_team"))
    if team is None or not team_is_open(team, now):
        return None
    since = now - timedelta(hours=14)
    came = list(shifts.filter(after_hours=True, requested_at__gte=since).order_by("requested_at"))
    if not came:
        return None
    filled = [s for s in came if s.status in (Shift.STATUS_FILLED, Shift.STATUS_WORKED) and s.supplier_id]
    times = [int((s.filled_at - s.requested_at).total_seconds() // 60) for s in filled if s.filled_at]
    weekday = (team.hours or {}).get("sun" if services.local(now).weekday() >= 5 else "mon") or ["", ""]
    return {
        "count": len(came),
        "filled": len(filled),
        "open": sum(1 for s in came if s.status == Shift.STATUS_OPEN),
        "fastest_minutes": min(times) if times else None,
        "closed_from": weekday[1],
        "opened_at": weekday[0],
        "shift_ids": [s.id for s in came],
    }


def nova_line(open_shifts, now):
    """NOVA-17: what is at risk and why, written from the same records."""
    at_risk = [s for s in open_shifts if services.is_at_risk(s, now)]
    if not at_risk:
        return ""
    shift = sorted(at_risk, key=lambda s: s.starts_at)[0]
    start = services.local(shift.starts_at).strftime("%H:%M")
    reasons = []
    if shift.stage == Shift.STAGE_WITH_SUPPLIER:
        request = shift.supplier_requests.filter(status=SupplierRequest.STATUS_OPEN).order_by("sent_at").first()
        if request:
            minutes = int((now - request.sent_at).total_seconds() // 60)
            reasons.append(f"{request.supplier.name} has not offered anyone for {minutes} minutes")
    elif shift.stage in (Shift.STAGE_WITH_TEAM, Shift.STAGE_BACK_WITH_TEAM):
        reasons.append("nobody has been asked yet")
    elif shift.stage == Shift.STAGE_ASKED_ONE:
        reasons.append("the worker asked has not answered")
    return f"{shift.site.name} {start} is at risk: {', and '.join(reasons) or 'it starts soon'}."


class ShiftRequestOptionsView(ShiftModuleMixin, APIView):
    """SHF-10, SHF-17. What the request page offers this person."""

    def get(self, request):
        viewer = viewer_for(request)
        if not self.check_module() or not viewer.can("shifts", "create"):
            return _denied()
        if viewer.scope("shifts") == "all":
            sites = Site.objects.filter(status=Site.STATUS_ACTIVE).order_by("name")
            primary = None
        else:
            sites = Site.objects.filter(id__in=viewer.site_ids).order_by("name")
            primary = primary_site_id(viewer.membership)
        roles = RoleDefinition.objects.filter(is_active=True).order_by("name")
        profiles = {p.site_id: p for p in SiteProfile.objects.filter(site__in=sites).prefetch_related("needs")}
        default_role = roles.first()
        return Response(
            {
                "sites": [
                    {
                        "id": site.id,
                        "name": site.name,
                        "address": services._site_address(site),
                        "needs": [{"id": r.id, "name": r.name} for r in (profiles[site.id].needs.all() if site.id in profiles else [])],
                        "goes": {k: v for k, v in services.where_it_goes(site, default_role).items() if k != "supplier"},
                    }
                    for site in sites
                ],
                "primary_site_id": primary or (sites[0].id if sites else None),
                "roles": [{"id": r.id, "name": r.name} for r in roles],
                "qualifications": [
                    {"id": r.id, "name": r.name} for r in WorkflowRequirement.objects.filter(is_qualification=True, is_active=True)
                ],
                "reasons": [{"key": k, "label": v} for k, v in Shift.REASON_CHOICES],
            }
        )


class ShiftCreateView(ShiftModuleMixin, APIView):
    def post(self, request):
        viewer = viewer_for(request)
        if not self.check_module() or not viewer.can("shifts", "create"):
            return _denied()
        data = request.data
        site = Site.objects.filter(pk=data.get("site_id")).first()
        role = RoleDefinition.objects.filter(pk=data.get("role_id")).first()
        if not site or not role:
            return _error("Pick a site and a role.")
        if viewer.scope("shifts") != "all" and site.id not in viewer.site_ids:
            return _denied("You can only ask for your own sites.")
        try:
            day = date.fromisoformat(data.get("date"))
            start = time.fromisoformat(data.get("start"))
            end = time.fromisoformat(data.get("end"))
        except (TypeError, ValueError):
            return _error("Give the date, the start and the end.")
        named = Worker.objects.filter(pk=data.get("named_worker_id")).first() if data.get("named_worker_id") else None
        try:
            shifts = services.request_shifts(
                requester=request.user,
                site=site,
                role=role,
                day=day,
                start=start,
                end=end,
                count=int(data.get("count") or 1),
                reason=data.get("reason") or "sick_call",
                note=data.get("note") or "",
                extra_need_ids=[int(i) for i in data.get("need_ids") or []],
                named_worker=named,
            )
        except services.ShiftError as exc:
            return _error(exc)
        now = timezone.now()
        return Response(
            {"shifts": [serializers.shift_summary(s, viewer, now) for s in shifts], "first_id": shifts[0].id},
            status=status.HTTP_201_CREATED,
        )


class ShiftDetailView(ShiftModuleMixin, APIView):
    """SHF-46. One shift, opened."""

    def get(self, request, pk):
        viewer = viewer_for(request)
        if not self.check_module() or not viewer.can("shifts", "view"):
            return _denied()
        shift = scoped_shifts(viewer).filter(pk=pk).first()
        if shift is None:
            return _denied()
        services.mark_opened(shift, request.user)
        return Response(serializers.shift_detail(shift, viewer, timezone.now()))


class ShiftActionView(ShiftModuleMixin, APIView):
    """The scheduler's buttons on a shift, and the requester's cancel."""

    DECIDE = {"ask", "assign", "offer-all", "assign-yes", "take-back", "send", "answer-by-phone", "remind"}

    def post(self, request, pk, action):
        viewer = viewer_for(request)
        if not self.check_module():
            return _denied()
        shift = scoped_shifts(viewer).filter(pk=pk).first()
        if shift is None:
            return _denied()
        needed = "decide" if action in self.DECIDE else ("close" if action == "cancel" else "change")
        if not viewer.can("shifts", needed):
            return _denied()
        data = request.data
        user = request.user
        try:
            if action == "ask":
                services.ask(shift, get_object_or_404(Worker, pk=data.get("worker_id")), user)
            elif action == "assign":
                services.assign(shift, get_object_or_404(Worker, pk=data.get("worker_id")), user)
            elif action == "offer-all":
                services.offer_all(shift, user)
            elif action == "assign-yes":
                services.assign_from_yes(shift, get_object_or_404(ShiftOffer, pk=data.get("offer_id"), shift=shift), user)
            elif action == "take-back":
                services.take_back(shift, user)
            elif action == "send":
                ids = data.get("supplier_ids") or []
                suppliers = list(Supplier.objects.filter(pk__in=ids))
                if not suppliers:
                    return _error("Pick at least one.")
                asked_for = Worker.objects.filter(pk=data.get("asked_for_id")).first() if data.get("asked_for_id") else None
                services.send_to_suppliers(shift, suppliers, by_user=user, asked_for=asked_for)
            elif action == "answer-by-phone":
                offer = get_object_or_404(ShiftOffer, pk=data.get("offer_id"), shift=shift)
                result = services.answer_offer(offer, bool(data.get("accept")), by_phone=True, by_user=user)
                if result["result"] == "gone":
                    return _error(result["message"])
            elif action == "remind":
                for supplier_request in shift.supplier_requests.filter(status=SupplierRequest.STATUS_OPEN):
                    services.notify(
                        services.supplier_contact_ids(supplier_request.supplier_id),
                        title=f"Reminder: shift to fill, {shift.site.name}, {services.when_label(shift)}",
                        link=f"/supplier/shifts/{shift.id}",
                        record=shift,
                        event="supplier_request.reminded",
                    )
                services.record_activity(shift, "reminded", f"{services._name(user)} reminded the supplier.", actor=user)
            elif action == "cancel":
                services.cancel(shift, user, (data.get("reason") or "").strip())
            elif action == "did-not-arrive":
                services.supplier_drop(shift, shift.supplier_id, user, data.get("reason") or "Did not arrive", did_not_arrive=True)
            else:
                return Response({"detail": "Unknown action."}, status=status.HTTP_404_NOT_FOUND)
        except services.ShiftError as exc:
            return _error(exc)
        shift.refresh_from_db()
        return Response(serializers.shift_detail(shift, viewer, timezone.now()))


class ShiftExportView(ShiftModuleMixin, APIView):
    """The Download button: the shifts this person may see, as a file (INT-06)."""

    def get(self, request):
        viewer = viewer_for(request)
        if not self.check_module() or not viewer.can("shifts", "view"):
            return _denied()
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="shifts.csv"'
        writer = csv.writer(response)
        rates = viewer.sees("rates")
        writer.writerow(["Shift", "Site", "Role", "Start", "End", "Status", "Who is coming", "Came through"] + (["Rate", "Cost"] if rates else []))
        for shift in scoped_shifts(viewer).order_by("starts_at"):
            row = [
                shift.number,
                shift.site.name,
                shift.role.name,
                services.local(shift.starts_at).isoformat(),
                services.local(shift.ends_at).isoformat(),
                shift.get_status_display(),
                shift.filled_worker.full_name if shift.filled_worker else "",
                shift.supplier.name if shift.supplier_id else ("Own staff" if shift.filled_worker_id else ""),
            ]
            if rates:
                row += [shift.rate or "", shift.cost or ""]
            writer.writerow(row)
        return response


# --- The supplier's own Levv ----------------------------------------------------------


class SupplierShiftsView(ShiftModuleMixin, APIView):
    """SHF-25. Open shifts the supplier may fill, and its own."""

    allowed_sides = SUPPLIER_ONLY

    def get(self, request):
        viewer = viewer_for(request)
        if not self.check_module():
            return _denied()
        now = timezone.now()
        open_ids = SupplierRequest.objects.filter(supplier_id=viewer.supplier_id, status=SupplierRequest.STATUS_OPEN).values_list("shift_id", flat=True)
        open_shifts = Shift.objects.filter(id__in=open_ids, status=Shift.STATUS_OPEN).order_by("starts_at")
        mine = Shift.objects.filter(supplier_id=viewer.supplier_id).exclude(status=Shift.STATUS_CANCELLED).order_by("-starts_at")
        return Response(
            {
                "open": [serializers.supplier_shift(s, viewer, now) for s in open_shifts],
                "mine": [serializers.supplier_shift(s, viewer, now) for s in mine[:60]],
            }
        )


def _supplier_shift(viewer, pk):
    sent = SupplierRequest.objects.filter(supplier_id=viewer.supplier_id, shift_id=pk).exists()
    filled = Shift.objects.filter(pk=pk, supplier_id=viewer.supplier_id).exists()
    return Shift.objects.filter(pk=pk).first() if (sent or filled) else None


class SupplierShiftDetailView(ShiftModuleMixin, APIView):
    """SHF-26. Offer a person."""

    allowed_sides = SUPPLIER_ONLY

    def get(self, request, pk):
        viewer = viewer_for(request)
        shift = _supplier_shift(viewer, pk)
        if shift is None:
            return _denied()
        return Response(serializers.supplier_shift(shift, viewer, timezone.now(), with_candidates=True))

    def post(self, request, pk, action=None):
        viewer = viewer_for(request)
        shift = _supplier_shift(viewer, pk)
        if shift is None:
            return _denied()
        try:
            if action == "offer":
                worker = supplier_workers(Supplier.objects.get(pk=viewer.supplier_id)).filter(pk=request.data.get("worker_id")).first()
                if worker is None:
                    return _error("Pick one of your people.")
                result = services.supplier_offer(shift, viewer.supplier_id, worker, request.user)
                shift.refresh_from_db()
                data = serializers.supplier_shift(shift, viewer, timezone.now(), with_candidates=True)
                data["result"] = result
                return Response(data)
            if action == "drop":
                services.supplier_drop(shift, viewer.supplier_id, request.user, (request.data.get("reason") or "").strip() or "Taken off by the supplier")
                shift.refresh_from_db()
                return Response(serializers.supplier_shift(shift, viewer, timezone.now()))
        except services.ShiftError as exc:
            return _error(exc)
        return Response({"detail": "Unknown action."}, status=status.HTTP_404_NOT_FOUND)
