from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom manager using email as the unique authentication identifier."""

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        normalized_email = self.normalize_email(email).lower()
        role = extra_fields.get("role", User.Role.STUDENT)
        if "approval_status" not in extra_fields:
            extra_fields["approval_status"] = (
                User.ApprovalStatus.PENDING
                if role == User.Role.STUDENT
                else User.ApprovalStatus.APPROVED
            )
        user = self.model(email=normalized_email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("approval_status", User.ApprovalStatus.APPROVED)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email=email, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Central platform user supporting Admin, Counsellor, and Student roles."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        COUNSELLOR = "COUNSELLOR", "Counsellor"
        STUDENT = "STUDENT", "Student"

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    email = models.EmailField(unique=True, max_length=255)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.email} - {self.role})"

    @property
    def is_approved_account(self) -> bool:
        if self.role != self.Role.STUDENT:
            return True
        return self.approval_status == self.ApprovalStatus.APPROVED


class AccountApproval(models.Model):
    """Audit trail for student registration approval and rejection decisions."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="approval_records",
    )
    status = models.CharField(
        max_length=20,
        choices=User.ApprovalStatus.choices,
        default=User.ApprovalStatus.PENDING,
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_approvals",
    )
    remarks = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def mark_decision(self, status: str, reviewer: User, remarks: str = "") -> None:
        self.status = status
        self.reviewed_by = reviewer
        self.remarks = remarks
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "reviewed_by", "remarks", "reviewed_at"])
