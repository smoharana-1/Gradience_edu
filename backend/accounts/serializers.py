from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.tokens import RefreshToken

from counsellors.models import CounsellorProfile
from students.models import StudentProfile

from .models import AccountApproval, User


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "approval_status",
            "is_active",
            "created_at",
        )
        read_only_fields = fields


class StudentRegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    state = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    highest_qualification = serializers.CharField(
        max_length=120, required=False, allow_blank=True, default=""
    )
    preferred_course = serializers.CharField(
        max_length=150, required=False, allow_blank=True, default=""
    )

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        profile_fields = {
            "state": validated_data.pop("state", ""),
            "city": validated_data.pop("city", ""),
            "highest_qualification": validated_data.pop("highest_qualification", ""),
            "preferred_course": validated_data.pop("preferred_course", ""),
        }
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"].strip(),
            phone=validated_data.get("phone", "").strip(),
            role=User.Role.STUDENT,
            approval_status=User.ApprovalStatus.PENDING,
        )
        StudentProfile.objects.create(user=user, **profile_fields)
        AccountApproval.objects.create(
            user=user,
            status=User.ApprovalStatus.PENDING,
            remarks="Awaiting initial Admin review.",
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict) -> dict:
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        request = self.context.get("request")
        user = authenticate(request=request, email=email, password=password)

        if user is None:
            raise AuthenticationFailed("Invalid email or password.")
        if not user.is_active:
            raise PermissionDenied("This account has been deactivated. Contact an administrator.")

        if user.role == User.Role.STUDENT and user.approval_status != User.ApprovalStatus.APPROVED:
            latest_approval = user.approval_records.first()
            remarks = latest_approval.remarks if latest_approval else ""
            if user.approval_status == User.ApprovalStatus.PENDING:
                raise PermissionDenied(
                    {
                        "code": "ACCOUNT_PENDING_APPROVAL",
                        "approval_status": user.approval_status,
                        "detail": "Your student account is pending Admin approval. Please check back soon.",
                    }
                )
            raise PermissionDenied(
                {
                    "code": "ACCOUNT_REJECTED",
                    "approval_status": user.approval_status,
                    "remarks": remarks,
                    "detail": "Your student registration was not approved.",
                }
            )

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserSummarySerializer(user).data,
        }


class ApprovalDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[User.ApprovalStatus.APPROVED, User.ApprovalStatus.REJECTED]
    )
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class StudentApprovalQueueSerializer(serializers.ModelSerializer):
    state = serializers.CharField(source="student_profile.state", default="", read_only=True)
    city = serializers.CharField(source="student_profile.city", default="", read_only=True)
    highest_qualification = serializers.CharField(
        source="student_profile.highest_qualification", default="", read_only=True
    )
    preferred_course = serializers.CharField(
        source="student_profile.preferred_course", default="", read_only=True
    )
    latest_remarks = serializers.SerializerMethodField()
    reviewed_at = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "approval_status",
            "created_at",
            "state",
            "city",
            "highest_qualification",
            "preferred_course",
            "latest_remarks",
            "reviewed_at",
        )

    def get_latest_remarks(self, obj: User) -> str:
        latest = obj.approval_records.first()
        return latest.remarks if latest else ""

    def get_reviewed_at(self, obj: User):
        latest = obj.approval_records.first()
        return latest.reviewed_at if latest else None


class CreateCounsellorSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    employee_code = serializers.CharField(max_length=32)
    specialization = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    bio = serializers.CharField(required=False, allow_blank=True, default="")
    max_active_leads = serializers.IntegerField(min_value=1, max_value=500, default=50)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate_employee_code(self, value: str) -> str:
        code = value.strip().upper()
        if CounsellorProfile.objects.filter(employee_code=code).exists():
            raise serializers.ValidationError("This employee code is already assigned.")
        return code

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data: dict) -> CounsellorProfile:
        created_by = self.context.get("created_by")
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"].strip(),
            phone=validated_data.get("phone", "").strip(),
            role=User.Role.COUNSELLOR,
            approval_status=User.ApprovalStatus.APPROVED,
        )
        return CounsellorProfile.objects.create(
            user=user,
            employee_code=validated_data["employee_code"],
            specialization=validated_data.get("specialization", "").strip(),
            bio=validated_data.get("bio", "").strip(),
            max_active_leads=validated_data.get("max_active_leads", 50),
            created_by=created_by,
        )


class CounsellorListSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)
    assigned_students_count = serializers.IntegerField(
        source="assigned_students.count", read_only=True
    )

    class Meta:
        model = CounsellorProfile
        fields = (
            "id",
            "user",
            "employee_code",
            "specialization",
            "bio",
            "max_active_leads",
            "is_available",
            "assigned_students_count",
            "created_at",
        )
