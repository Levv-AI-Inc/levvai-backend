from django.db import connection
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Membership
from apps.masterdata.models import Site
from apps.people.models import MembershipSite, Team, TeamMember
from apps.people.services import supervisor_user_ids, team_hours_label, team_is_open
from apps.shifts.models import SiteProfile
from apps.tenancy.access import COMPANY_ONLY, IsTenantViewer, viewer_for
from apps.tenancy.models import AccessRole


def _sites(membership):
    rows = MembershipSite.objects.filter(membership_id=membership.id).select_related("site")
    return [{"id": r.site_id, "name": r.site.name, "primary": r.is_primary} for r in rows]


class UserListView(APIView):
    """PPL-01, PPL-03, PPL-11. Everyone at the company who signs in, with the
    sites their role covers. Supplier contacts and workers are not listed."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def get(self, request):
        viewer = viewer_for(request)
        if not viewer.can("users", "view"):
            return Response({"detail": "No access."}, status=status.HTTP_403_FORBIDDEN)
        roles = {r.base_role: r.name for r in AccessRole.objects.all()}
        teams = {}
        for member in TeamMember.objects.select_related("team"):
            teams.setdefault(member.membership_id, []).append(member.team.name)
        memberships = (
            Membership.objects.filter(tenant_id=connection.tenant.id)
            .exclude(role=Membership.ROLE_SUPPLIER)
            .select_related("user")
            .order_by("user__last_name", "user__first_name")
        )
        return Response(
            [
                {
                    "membership_id": m.id,
                    "number": f"USR-{m.user_id:05d}",
                    "name": f"{m.user.first_name} {m.user.last_name}".strip() or m.user.email,
                    "email": m.user.email,
                    "role": roles.get(m.role, m.get_role_display()),
                    "status": m.get_status_display(),
                    "sites": _sites(m),
                    "teams": teams.get(m.id, []),
                    "last_sign_in": m.user.last_login,
                }
                for m in memberships
            ]
        )


class TeamListView(APIView):
    """PPL-14, PPL-32. Teams, their members and their hours."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def get(self, request):
        out = []
        for team in Team.objects.all():
            members = Membership.objects.filter(id__in=team.members.values_list("membership_id", flat=True)).select_related("user")
            out.append(
                {
                    "key": team.key,
                    "name": team.name,
                    "any_member_can_act": team.any_member_can_act,
                    "hours": team.hours,
                    "hours_label": team_hours_label(team),
                    "timezone": team.timezone,
                    "open_now": team_is_open(team),
                    "members": [f"{m.user.first_name} {m.user.last_name}".strip() for m in members],
                }
            )
        return Response(out)


class SiteListView(APIView):
    """CMP-06, CMP-14. Sites with what a shift there needs and who supervises it."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def get(self, request):
        from apps.accounts.models import User
        from apps.masterdata.models import SupplierCoverage

        out = []
        for site in Site.objects.order_by("name"):
            profile = SiteProfile.objects.filter(site=site).prefetch_related("needs").first()
            supervisors = User.objects.filter(id__in=supervisor_user_ids(site.id, connection.tenant.id))
            order = SupplierCoverage.objects.filter(site=site, is_active=True, rank__isnull=False).select_related("supplier").order_by("rank")
            out.append(
                {
                    "id": site.id,
                    "code": site.code,
                    "name": site.name,
                    "address": f"{site.address_line1}, {site.city}, {site.state_province}",
                    "status": site.get_status_display(),
                    "program_kind": profile.program_kind if profile else "",
                    "cost_center": profile.cost_center.code if profile and profile.cost_center else None,
                    "needs": [n.name for n in profile.needs.all()] if profile else [],
                    "standing_note": profile.standing_note if profile else "",
                    "supervisors": [f"{u.first_name} {u.last_name}" for u in supervisors],
                    "supplier_order": list(dict.fromkeys(c.supplier.name for c in order)),
                }
            )
        return Response(out)
