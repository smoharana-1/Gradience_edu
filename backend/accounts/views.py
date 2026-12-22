from django.conf import settings
from django.db import connection, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.services import log_audit_event
from counsellors.models import CounsellorProfile

from .models import AccountApproval, User
from .permissions import IsAdminRole, IsApprovedStudent, IsCounsellorRole
from .serializers import (
    ApprovalDecisionSerializer,
    CounsellorListSerializer,
    CreateCounsellorSerializer,
    LoginSerializer,
    StudentApprovalQueueSerializer,
    StudentRegistrationSerializer,
    UserSummarySerializer,
)


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        connection.ensure_connection()
        return Response(
            {
                "status": "ok",
                "database_engine": settings.DB_ENGINE,
                "service": "gradient-edu-api",
            }
        )


class StudentRegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = StudentRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_audit_event(
            request=request,
            actor=user,
            action="STUDENT_REGISTERED",
            target_type="User",
            target_id=user.id,
            metadata={"email": user.email},
        )
        return Response(
            {
                "message": "Registration submitted successfully. Your account is pending Admin approval.",
                "user": UserSummarySerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except (AuthenticationFailed, PermissionDenied) as exc:
            log_audit_event(
                request=request,
                action="LOGIN_BLOCKED_OR_FAILED",
                target_type="User",
                metadata={
                    "email": str(request.data.get("email", "")).strip().lower(),
                    "reason": str(exc.detail),
                },
            )
            raise

        payload = serializer.validated_data
        user = User.objects.get(id=payload["user"]["id"])
        log_audit_event(
            request=request,
            actor=user,
            action="LOGIN_SUCCESS",
            target_type="User",
            target_id=user.id,
            metadata={"role": user.role},
        )
        return Response(payload, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        data = {"user": UserSummarySerializer(user).data}
        if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
            sp = user.student_profile
            data["student_profile"] = {
                "state": sp.state,
                "city": sp.city,
                "highest_qualification": sp.highest_qualification,
                "preferred_course": sp.preferred_course,
                "assigned_counsellor": (
                    {
                        "id": sp.assigned_counsellor.id,
                        "full_name": sp.assigned_counsellor.user.full_name,
                        "email": sp.assigned_counsellor.user.email,
                        "employee_code": sp.assigned_counsellor.employee_code,
                    }
                    if sp.assigned_counsellor
                    else None
                ),
            }
        elif user.role == User.Role.COUNSELLOR and hasattr(user, "counsellor_profile"):
            cp = user.counsellor_profile
            data["counsellor_profile"] = {
                "id": cp.id,
                "employee_code": cp.employee_code,
                "specialization": cp.specialization,
                "max_active_leads": cp.max_active_leads,
                "is_available": cp.is_available,
            }
        return Response(data)


class AdminOverviewView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        students = User.objects.filter(role=User.Role.STUDENT)
        recent_logs = AuditLog.objects.select_related("actor")[:10]
        return Response(
            {
                "stats": {
                    "pending_approvals": students.filter(
                        approval_status=User.ApprovalStatus.PENDING
                    ).count(),
                    "approved_students": students.filter(
                        approval_status=User.ApprovalStatus.APPROVED
                    ).count(),
                    "rejected_students": students.filter(
                        approval_status=User.ApprovalStatus.REJECTED
                    ).count(),
                    "total_counsellors": CounsellorProfile.objects.count(),
                },
                "recent_audit_logs": [
                    {
                        "id": log.id,
                        "actor_email": log.actor.email if log.actor else "system/anonymous",
                        "action": log.action,
                        "target_type": log.target_type,
                        "target_id": log.target_id,
                        "created_at": log.created_at,
                    }
                    for log in recent_logs
                ],
            }
        )


class AdminApprovalListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        status_filter = request.query_params.get("status", User.ApprovalStatus.PENDING).upper()
        queryset = User.objects.filter(role=User.Role.STUDENT).select_related("student_profile")
        if status_filter != "ALL":
            if status_filter not in User.ApprovalStatus.values:
                return Response(
                    {"detail": "Invalid status filter. Use PENDING, APPROVED, REJECTED, or ALL."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(approval_status=status_filter)
        serializer = StudentApprovalQueueSerializer(queryset, many=True)
        return Response({"results": serializer.data})


class AdminApprovalDecisionView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def post(self, request, user_id: int):
        student_user = get_object_or_404(User, id=user_id, role=User.Role.STUDENT)
        serializer = ApprovalDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        decision = serializer.validated_data["decision"]
        remarks = serializer.validated_data.get("remarks", "").strip()

        student_user.approval_status = decision
        student_user.save(update_fields=["approval_status", "updated_at"])

        approval_record = student_user.approval_records.filter(
            status=User.ApprovalStatus.PENDING
        ).first()
        if approval_record is None:
            approval_record = AccountApproval.objects.create(user=student_user)
        approval_record.mark_decision(status=decision, reviewer=request.user, remarks=remarks)

        log_audit_event(
            request=request,
            actor=request.user,
            action=f"STUDENT_{decision}",
            target_type="User",
            target_id=student_user.id,
            metadata={"student_email": student_user.email, "remarks": remarks},
        )

        return Response(
            {
                "message": f"Student account marked as {decision}.",
                "student": StudentApprovalQueueSerializer(student_user).data,
            }
        )


class AdminCounsellorListCreateView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        counsellors = CounsellorProfile.objects.select_related("user").all()
        return Response({"results": CounsellorListSerializer(counsellors, many=True).data})

    def post(self, request):
        serializer = CreateCounsellorSerializer(
            data=request.data,
            context={"created_by": request.user},
        )
        serializer.is_valid(raise_exception=True)
        counsellor = serializer.save()
        log_audit_event(
            request=request,
            actor=request.user,
            action="COUNSELLOR_CREATED",
            target_type="CounsellorProfile",
            target_id=counsellor.id,
            metadata={
                "counsellor_email": counsellor.user.email,
                "employee_code": counsellor.employee_code,
            },
        )
        return Response(
            {
                "message": "Counsellor account created successfully.",
                "counsellor": CounsellorListSerializer(counsellor).data,
            },
            status=status.HTTP_201_CREATED,
        )


class StudentDashboardView(APIView):
    permission_classes = [IsApprovedStudent]

    def get(self, request):
        profile = getattr(request.user, "student_profile", None)
        return Response(
            {
                "user": UserSummarySerializer(request.user).data,
                "profile": {
                    "state": profile.state if profile else "",
                    "city": profile.city if profile else "",
                    "highest_qualification": profile.highest_qualification if profile else "",
                    "preferred_course": profile.preferred_course if profile else "",
                    "assigned_counsellor": (
                        {
                            "full_name": profile.assigned_counsellor.user.full_name,
                            "email": profile.assigned_counsellor.user.email,
                            "specialization": profile.assigned_counsellor.specialization,
                        }
                        if profile and profile.assigned_counsellor
                        else None
                    ),
                },
                "phase_status": "Phase 1 active: account approved. College search, AI recommendations & applications arrive in Phases 2-5.",
            }
        )


class CounsellorDashboardView(APIView):
    permission_classes = [IsCounsellorRole]

    def get(self, request):
        profile = getattr(request.user, "counsellor_profile", None)
        return Response(
            {
                "user": UserSummarySerializer(request.user).data,
                "profile": {
                    "employee_code": profile.employee_code if profile else "",
                    "specialization": profile.specialization if profile else "",
                    "max_active_leads": profile.max_active_leads if profile else 50,
                    "is_available": profile.is_available if profile else True,
                    "assigned_students_count": profile.assigned_students.count() if profile else 0,
                },
                "phase_status": "Phase 1 active: counsellor portal ready. Lead CRM, follow-ups & counselling notes arrive in Phase 3.",
            }
        )
