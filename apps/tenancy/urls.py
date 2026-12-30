"""URLs for the tenant-configured parts of the product. Mounted under /api/."""

from django.urls import include, path

from apps.people.views import SiteListView, TeamListView, UserListView
from apps.shifts import views as shifts
from apps.tenancy.views import ModulesView, PoliciesView, RolesView, TenantConfigView
from apps.workforce import views as workforce

urlpatterns = [
    # Tenant configuration (the skin).
    path("tenant/config", TenantConfigView.as_view(), name="tenant-config"),
    path("tenant/modules", ModulesView.as_view(), name="tenant-modules"),
    path("tenant/policies", PoliciesView.as_view(), name="tenant-policies"),
    path("tenant/roles", RolesView.as_view(), name="tenant-roles"),
    # People and organisation.
    path("people/users", UserListView.as_view(), name="people-users"),
    path("people/teams", TeamListView.as_view(), name="people-teams"),
    path("people/sites", SiteListView.as_view(), name="people-sites"),
    path("", include("apps.notifications.urls")),
    # Shift cover, company side.
    path("shifts", shifts.ShiftListView.as_view(), name="shifts-list"),
    path("shifts/request-options", shifts.ShiftRequestOptionsView.as_view(), name="shifts-request-options"),
    path("shifts/export", shifts.ShiftExportView.as_view(), name="shifts-export"),
    path("shifts/<int:pk>", shifts.ShiftDetailView.as_view(), name="shifts-detail"),
    path("shifts/<int:pk>/<slug:action>", shifts.ShiftActionView.as_view(), name="shifts-action"),
    # Workers and supplier records, company side.
    path("workforce/workers", workforce.WorkerListView.as_view(), name="workforce-workers"),
    path("workforce/workers/<int:pk>", workforce.WorkerDetailView.as_view(), name="workforce-worker"),
    path("workforce/workers/<int:pk>/<slug:action>", workforce.WorkerDetailView.as_view(), name="workforce-worker-action"),
    path("workforce/suppliers", workforce.SupplierRecordListView.as_view(), name="workforce-suppliers"),
    path("workforce/suppliers/<int:pk>", workforce.SupplierRecordDetailView.as_view(), name="workforce-supplier"),
    # The supplier's own Levv.
    path("supplier/shifts", shifts.SupplierShiftsView.as_view(), name="supplier-shifts"),
    path("supplier/shifts/<int:pk>", shifts.SupplierShiftDetailView.as_view(), name="supplier-shift"),
    path("supplier/shifts/<int:pk>/<slug:action>", shifts.SupplierShiftDetailView.as_view(), name="supplier-shift-action"),
    path("supplier/people", workforce.SupplierPeopleView.as_view(), name="supplier-people"),
    path("supplier/people/<int:pk>", workforce.SupplierPersonView.as_view(), name="supplier-person"),
    path("supplier/people/<int:pk>/<slug:action>", workforce.SupplierPersonView.as_view(), name="supplier-person-action"),
    # The worker portal.
    path("portal/me", workforce.PortalMeView.as_view(), name="portal-me"),
    path("portal/offers", workforce.PortalOffersView.as_view(), name="portal-offers"),
    path("portal/offers/<int:pk>/answer", workforce.PortalOffersView.as_view(), name="portal-offer-answer"),
    path("portal/shifts", workforce.PortalShiftsView.as_view(), name="portal-shifts"),
    path("portal/shifts/<int:pk>/cannot-make-it", workforce.PortalShiftsView.as_view(), name="portal-shift-cannot"),
    path("portal/proofs", workforce.PortalProofsView.as_view(), name="portal-proofs"),
    path("portal/details", workforce.PortalDetailsView.as_view(), name="portal-details"),
    path("portal/onboarding", workforce.PortalOnboardingView.as_view(), name="portal-onboarding"),
    path("portal/onboarding/submit", workforce.PortalOnboardingView.as_view(), name="portal-onboarding-submit"),
    path("portal/onboarding/<int:pk>", workforce.PortalOnboardingView.as_view(), name="portal-onboarding-task"),
    path("portal/join/<str:token>", workforce.PortalJoinView.as_view(), name="portal-join"),
]
