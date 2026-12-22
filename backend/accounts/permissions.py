from rest_framework.permissions import BasePermission

from .models import User


class HasRolePermission(BasePermission):
    """Base permission enforcing a specific platform user role."""

    required_role: str | None = None

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return user.role == self.required_role


class IsAdminRole(HasRolePermission):
    required_role = User.Role.ADMIN


class IsCounsellorRole(HasRolePermission):
    required_role = User.Role.COUNSELLOR


class IsApprovedStudent(HasRolePermission):
    required_role = User.Role.STUDENT
    message = "Your student account is awaiting Admin approval."

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        return request.user.approval_status == User.ApprovalStatus.APPROVED
