from django.conf import settings
from django.db import models


class StudentProfile(models.Model):
    """Academic profile, preferences, and counsellor assignment for a student."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    date_of_birth = models.DateField(null=True, blank=True)
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    highest_qualification = models.CharField(max_length=120, blank=True)
    tenth_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    twelfth_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    graduation_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    entrance_exam_name = models.CharField(max_length=100, blank=True)
    entrance_exam_score = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    preferred_course = models.CharField(max_length=150, blank=True)
    preferred_specialization = models.CharField(max_length=150, blank=True)
    preferred_locations = models.CharField(max_length=255, blank=True)
    budget_max = models.PositiveIntegerField(null=True, blank=True)
    assigned_counsellor = models.ForeignKey(
        "counsellors.CounsellorProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_students",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"StudentProfile({self.user.email})"
