import os

from django.core.management.base import BaseCommand

from accounts.models import AccountApproval, User
from counsellors.models import CounsellorProfile
from students.models import StudentProfile


class Command(BaseCommand):
    help = "Seed initial Admin, sample Counsellor, and sample Student accounts for Phase 1."

    def handle(self, *args, **options):
        admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@gradientedu.com").strip().lower()
        admin_password = os.getenv("SEED_ADMIN_PASSWORD", "ChangeMe123!")

        admin_user, created = User.objects.get_or_create(
            email=admin_email,
            defaults={
                "full_name": "Gradient Edu Admin",
                "phone": "+91-9000000001",
                "role": User.Role.ADMIN,
                "approval_status": User.ApprovalStatus.APPROVED,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password(admin_password)
            admin_user.save()
            self.stdout.write(self.style.SUCCESS(f"Created Admin: {admin_email}"))
        else:
            self.stdout.write(f"Admin already exists: {admin_email}")

        counsellor_email = "counsellor@gradientedu.com"
        counsellor_user, c_created = User.objects.get_or_create(
            email=counsellor_email,
            defaults={
                "full_name": "Ananya Sharma",
                "phone": "+91-9000000002",
                "role": User.Role.COUNSELLOR,
                "approval_status": User.ApprovalStatus.APPROVED,
            },
        )
        if c_created:
            counsellor_user.set_password("Counsellor123!")
            counsellor_user.save()
            CounsellorProfile.objects.create(
                user=counsellor_user,
                employee_code="GE-CNS-001",
                specialization="Engineering & MBA Admissions",
                bio="Senior admission counsellor specializing in B.Tech, MBA, and MS pathways.",
                max_active_leads=40,
                created_by=admin_user,
            )
            self.stdout.write(self.style.SUCCESS(f"Created sample Counsellor: {counsellor_email}"))

        pending_email = "student.pending@gradientedu.com"
        pending_user, p_created = User.objects.get_or_create(
            email=pending_email,
            defaults={
                "full_name": "Rohan Verma",
                "phone": "+91-9000000003",
                "role": User.Role.STUDENT,
                "approval_status": User.ApprovalStatus.PENDING,
            },
        )
        if p_created:
            pending_user.set_password("Student123!")
            pending_user.save()
            StudentProfile.objects.create(
                user=pending_user,
                state="Maharashtra",
                city="Pune",
                highest_qualification="12th Science (PCM)",
                preferred_course="B.Tech Computer Science",
            )
            AccountApproval.objects.create(
                user=pending_user,
                status=User.ApprovalStatus.PENDING,
                remarks="Seeded pending student account for Admin review demo.",
            )
            self.stdout.write(self.style.SUCCESS(f"Created sample pending Student: {pending_email}"))
