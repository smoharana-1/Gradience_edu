from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from audit.models import AuditLog
from counsellors.models import CounsellorProfile
from students.models import StudentProfile

from .models import AccountApproval, User


class Phase1AuthAndApprovalTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@gradientedu.com",
            password="AdminPassword123!",
            full_name="System Admin",
        )
        self.register_url = reverse("student-register")
        self.login_url = reverse("auth-login")
        self.approvals_url = reverse("admin-approvals-list")
        self.counsellors_url = reverse("admin-counsellors")
        self.student_dashboard_url = reverse("student-dashboard")
        self.counsellor_dashboard_url = reverse("counsellor-dashboard")

    def test_health_endpoint(self):
        root_resp = self.client.get("/")
        self.assertEqual(root_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(root_resp.json()["status"], "running")

        resp = self.client.get(reverse("health-check"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["status"], "ok")

    def test_student_registration_creates_pending_account_and_blocks_login_until_approved(self):
        register_resp = self.client.post(
            self.register_url,
            {
                "email": "neha@example.com",
                "password": "StrongPassword123!",
                "full_name": "Neha Kulkarni",
                "phone": "9876543210",
                "state": "Karnataka",
                "city": "Bengaluru",
                "highest_qualification": "12th Science",
                "preferred_course": "B.Tech AI & Data Science",
            },
            format="json",
        )
        self.assertEqual(register_resp.status_code, status.HTTP_201_CREATED)
        student = User.objects.get(email="neha@example.com")
        self.assertEqual(student.role, User.Role.STUDENT)
        self.assertEqual(student.approval_status, User.ApprovalStatus.PENDING)
        self.assertTrue(StudentProfile.objects.filter(user=student, city="Bengaluru").exists())
        self.assertTrue(
            AccountApproval.objects.filter(user=student, status=User.ApprovalStatus.PENDING).exists()
        )

        # Pending student cannot log in
        login_resp = self.client.post(
            self.login_url,
            {"email": "neha@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(login_resp.data["code"], "ACCOUNT_PENDING_APPROVAL")

        # Admin approves student
        self.client.force_authenticate(user=self.admin)
        decision_url = reverse("admin-approval-decision", kwargs={"user_id": student.id})
        approve_resp = self.client.post(
            decision_url,
            {"decision": "APPROVED", "remarks": "Documents verified."},
            format="json",
        )
        self.assertEqual(approve_resp.status_code, status.HTTP_200_OK)
        student.refresh_from_db()
        self.assertEqual(student.approval_status, User.ApprovalStatus.APPROVED)

        # Now approved student can log in and access student dashboard
        self.client.force_authenticate(user=None)
        login_ok = self.client.post(
            self.login_url,
            {"email": "neha@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_ok.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_ok.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_ok.data['access']}")
        dash_resp = self.client.get(self.student_dashboard_url)
        self.assertEqual(dash_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_resp.data["user"]["email"], "neha@example.com")

    def test_rejected_student_cannot_login(self):
        student = User.objects.create_user(
            email="rejected@example.com",
            password="StrongPassword123!",
            full_name="Rejected Student",
            role=User.Role.STUDENT,
        )
        StudentProfile.objects.create(user=student)
        AccountApproval.objects.create(user=student, status=User.ApprovalStatus.PENDING)

        self.client.force_authenticate(user=self.admin)
        decision_url = reverse("admin-approval-decision", kwargs={"user_id": student.id})
        resp = self.client.post(
            decision_url,
            {"decision": "REJECTED", "remarks": "Incomplete details"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        login_resp = self.client.post(
            self.login_url,
            {"email": "rejected@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(login_resp.data["code"], "ACCOUNT_REJECTED")
        self.assertEqual(login_resp.data["remarks"], "Incomplete details")

    def test_admin_creates_counsellor_and_role_permissions_are_enforced(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(
            self.counsellors_url,
            {
                "email": "counsellor1@gradientedu.com",
                "password": "CounsellorPass123!",
                "full_name": "Vikram Rao",
                "phone": "9988776655",
                "employee_code": "GE-CNS-101",
                "specialization": "Medical & Biotech",
                "max_active_leads": 35,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CounsellorProfile.objects.filter(employee_code="GE-CNS-101").exists())
        self.assertTrue(AuditLog.objects.filter(action="COUNSELLOR_CREATED").exists())

        # Counsellor logs in
        self.client.force_authenticate(user=None)
        login_resp = self.client.post(
            self.login_url,
            {"email": "counsellor1@gradientedu.com", "password": "CounsellorPass123!"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)

        # Counsellor can access counsellor dashboard but NOT admin approvals
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_resp.data['access']}")
        self.assertEqual(self.client.get(self.counsellor_dashboard_url).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(self.approvals_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(self.student_dashboard_url).status_code, status.HTTP_403_FORBIDDEN)
