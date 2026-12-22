from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AdminApprovalDecisionView,
    AdminApprovalListView,
    AdminCounsellorListCreateView,
    AdminOverviewView,
    CounsellorDashboardView,
    HealthCheckView,
    LoginView,
    MeView,
    StudentDashboardView,
    StudentRegisterView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    # Auth
    path("auth/register/", StudentRegisterView.as_view(), name="student-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    # Admin Phase 1 endpoints
    path("admin/overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("admin/approvals/", AdminApprovalListView.as_view(), name="admin-approvals-list"),
    path(
        "admin/approvals/<int:user_id>/decision/",
        AdminApprovalDecisionView.as_view(),
        name="admin-approval-decision",
    ),
    path("admin/counsellors/", AdminCounsellorListCreateView.as_view(), name="admin-counsellors"),
    # Role dashboards (Phase 1)
    path("student/dashboard/", StudentDashboardView.as_view(), name="student-dashboard"),
    path("counsellor/dashboard/", CounsellorDashboardView.as_view(), name="counsellor-dashboard"),
]
