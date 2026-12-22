from django.conf import settings
from django.db import models


class CounsellorProfile(models.Model):
    """Counsellor-specific metadata and workload configuration."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="counsellor_profile",
    )
    employee_code = models.CharField(max_length=32, unique=True)
    specialization = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    max_active_leads = models.PositiveIntegerField(default=50)
    is_available = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_counsellors",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.employee_code} - {self.user.full_name}"
