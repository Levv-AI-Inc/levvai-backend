"""Who is asking, and what they may see and do (PPL-08, SOC-01, SEE-*).

Every API in the tenant-configured parts of the product builds a ``Viewer``
from the request and asks it, on the server, before reading or writing. Screens
only mirror these answers.
"""

from dataclasses import dataclass, field

from rest_framework.permissions import BasePermission

from apps.accounts.models import Membership, WorkerEngagement
from apps.accounts.profile import get_active_worker_profile
from apps.common.permissions import get_active_tenant_membership
from apps.tenancy.catalog import SIDE_COMPANY, SIDE_SUPPLIER, SIDE_WORKER
from apps.tenancy.models import AccessRole

ALL_FIELDS = {"rates": True, "hours": True, "answers": True, "documents": True}


@dataclass
class Viewer:
    user: object
    side: str
    membership: Membership | None = None
    access_role: AccessRole | None = None
    supplier_id: int | None = None
    worker_id: int | None = None
    site_ids: set = field(default_factory=set)

    @property
    def is_admin(self):
        return bool(self.membership and self.membership.role == Membership.ROLE_ADMIN)

    @property
    def role(self):
        if self.side == SIDE_WORKER:
            return "worker"
        return self.membership.role if self.membership else None

    @property
    def role_name(self):
        if self.access_role:
            return self.access_role.name
        return dict(Membership.ROLE_CHOICES).get(self.role, self.role or "")

    def scope(self, resource):
        if self.is_admin:
            return "all"
        if self.side == SIDE_WORKER:
            return "own"
        grant = (self.access_role.permissions if self.access_role else {}).get(resource) or {}
        return grant.get("scope", "none")

    def can(self, resource, action):
        if self.is_admin:
            return True
        if self.side == SIDE_WORKER:
            return False
        grant = (self.access_role.permissions if self.access_role else {}).get(resource) or {}
        return grant.get("scope", "none") != "none" and action in (grant.get("actions") or [])

    def sees(self, field_group):
        if self.is_admin:
            return True
        if self.side == SIDE_WORKER:
            return False
        fields = self.access_role.fields if self.access_role else {}
        return bool(fields.get(field_group, False))


def _site_ids_for(membership):
    from apps.people.models import MembershipSite

    ids = set(MembershipSite.objects.filter(membership_id=membership.id).values_list("site_id", flat=True))
    if membership.site_id:
        ids.add(membership.site_id)
    return ids


def viewer_for(request):
    """Resolve the person behind a request in the current tenant, or None."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return None
    cached = getattr(request, "_levv_viewer", None)
    if cached is not None:
        return cached

    viewer = None
    membership = get_active_tenant_membership(request)
    if membership:
        role = AccessRole.objects.filter(base_role=membership.role).first()
        side = SIDE_SUPPLIER if membership.role == Membership.ROLE_SUPPLIER else SIDE_COMPANY
        viewer = Viewer(
            user=user,
            side=side,
            membership=membership,
            access_role=role,
            supplier_id=membership.supplier_id if side == SIDE_SUPPLIER else None,
            site_ids=_site_ids_for(membership),
        )
    else:
        # A worker is not a member: they reach this tenant through an
        # engagement in *this* tenant only.
        profile = get_active_worker_profile(user)
        tenant = getattr(request, "tenant", None)
        if profile and tenant is not None:
            engagement = (
                WorkerEngagement.objects.filter(
                    worker_profile=profile,
                    tenant_id=tenant.id,
                    engagement_type=WorkerEngagement.TYPE_SHIFT_COVER,
                    status=WorkerEngagement.STATUS_ACTIVE,
                )
                .order_by("id")
                .first()
            )
            if engagement and engagement.worker_record_id:
                viewer = Viewer(user=user, side=SIDE_WORKER, worker_id=engagement.worker_record_id)

    request._levv_viewer = viewer
    return viewer


class IsTenantViewer(BasePermission):
    """Any company user, supplier contact or worker of this tenant."""

    def has_permission(self, request, view):
        viewer = viewer_for(request)
        if viewer is None:
            return False
        sides = getattr(view, "allowed_sides", None)
        return sides is None or viewer.side in sides


COMPANY_ONLY = (SIDE_COMPANY,)
SUPPLIER_ONLY = (SIDE_SUPPLIER,)
WORKER_ONLY = (SIDE_WORKER,)
