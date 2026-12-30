from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.common.views import healthz
from apps.tenants.api import TenantCreateView
from apps.tenants.views import provision_domain_task
from apps.accounts.api import (
    AdminUserDetailView,
    AdminUserInvitationListCreateView,
    AdminUserInvitationResendView,
    AdminUserInvitationRevokeView,
    AdminUserListView,
    SessionStatusView,
    SupplierPasswordLoginView,
    SupplierRegisterView,
    UserPasswordLoginView,
    UserRegisterView,
    UserInvitationAcceptView,
    WorkerContextView,
    WorkOSCallbackView,
    WorkOSLoginView,
)

urlpatterns = [
    path("healthz", healthz),
    path("admin/tenants", TenantCreateView.as_view(), name="tenants-admin-create"),
    path("admin/", include("apps.approvals.urls")),
    path("admin/", include("apps.policies.urls")),
    path("admin/", include("apps.rates.urls")),
    path("admin/", include("apps.masterdata.urls")),
    path("admin/", include("apps.workorders.urls")),
    # Tenant configuration and the parts it switches on (shift cover,
    # workers, the supplier's and the worker's own Levv).
    path("api/", include("apps.tenancy.urls")),
    path("api/", include("apps.approvals.urls")),
    path("api/", include("apps.policies.urls")),
    path("api/", include("apps.rates.urls")),
    path("api/", include("apps.masterdata.urls")),
    path("api/", include("apps.workorders.urls")),
    path("api/", include("apps.timesheets.urls")),
    path("", include("apps.intake.urls")),
    path("flowstudio-store/", include("apps.flowstudio.urls")),
    path("django-admin/", admin.site.urls),
    path("auth/", include("dj_rest_auth.urls")),
    path("auth/registration/", include("dj_rest_auth.registration.urls")),
    path("auth/password/register", SupplierRegisterView.as_view(), name="supplier-register"),
    path("auth/password/login", SupplierPasswordLoginView.as_view(), name="supplier-login"),
    path("auth/password/register-user", UserRegisterView.as_view(), name="user-register"),
    path("auth/password/login-user", UserPasswordLoginView.as_view(), name="user-login"),
    path("auth/workos/login", WorkOSLoginView.as_view(), name="workos-login"),
    path("auth/workos/callback", WorkOSCallbackView.as_view(), name="workos-callback"),
    path("api/admin/users", AdminUserListView.as_view(), name="admin-users-list"),
    path("api/admin/users/<int:membership_id>", AdminUserDetailView.as_view(), name="admin-users-detail"),
    path(
        "api/admin/user-invitations",
        AdminUserInvitationListCreateView.as_view(),
        name="admin-user-invitations-create",
    ),
    path(
        "api/admin/user-invitations/<int:invitation_id>/resend",
        AdminUserInvitationResendView.as_view(),
        name="admin-user-invitations-resend",
    ),
    path(
        "api/admin/user-invitations/<int:invitation_id>/revoke",
        AdminUserInvitationRevokeView.as_view(),
        name="admin-user-invitations-revoke",
    ),
    path(
        "api/admin/user-invitations/<str:token>/accept",
        UserInvitationAcceptView.as_view(),
        name="admin-user-invitations-accept",
    ),
    path("api/session", SessionStatusView.as_view(), name="session-status"),
    path("api/worker/context", WorkerContextView.as_view(), name="worker-context"),
    path("tasks/provision-domain", provision_domain_task),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
