"""Tests for Phase 11 Doctor Portal and Admin Portal workflows."""

from datetime import date, time, timedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from appointments.models import Notification
from doctors.models import AppointmentSlot, DoctorProfile, DoctorVerificationDoc
from wellness.models import Complaint

User = get_user_model()


class DoctorAndAdminPortalTest(TestCase):
    def setUp(self):
        self.doc_user = User.objects.create_user(
            email="dr_priya@example.com",
            full_name="Priya Sharma",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.admin_user = User.objects.create_user(
            email="admin_p11@example.com",
            full_name="Admin P11",
            password="Password!123",
            role=CustomUser.Role.ADMIN,
        )
        self.patient_user = User.objects.create_user(
            email="patient_p11@example.com",
            full_name="Patient P11",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )

    def tearDown(self):
        for doc in DoctorVerificationDoc.objects.all():
            if doc.document_file and doc.document_file.storage.exists(doc.document_file.name):
                doc.document_file.storage.delete(doc.document_file.name)

    def test_doctor_profile_doc_upload_admin_verify_and_slots(self):
        # 1. Doctor creates clinic profile
        self.client.force_login(self.doc_user)
        resp = self.client.post(
            reverse("doctors:dashboard"),
            {
                "medical_license_number": "APMC-2026-4455",
                "specialization": "Clinical Dermatology",
                "qualifications": "MBBS, MD (DVL)",
                "experience_years": 6,
                "clinic_name": "SkinCare Center",
                "clinic_address": "MG Road, Labbipet",
                "city": "Vijayawada",
                "state": "Andhra Pradesh",
                "pincode": "520010",
                "clinic_phone": "+91 9848012345",
                "consultation_fee": "500.00",
                "bio": "Experienced dermatologist.",
            },
        )
        self.assertRedirects(resp, reverse("doctors:dashboard"))
        doctor = DoctorProfile.objects.get(user=self.doc_user)
        self.assertEqual(doctor.verification_status, DoctorProfile.VerificationStatus.PENDING)

        # 2. Unverified doctor must NOT appear in public search
        search_before = self.client.get(reverse("doctors:search"))
        self.assertNotContains(search_before, "Priya Sharma")

        # 3. Upload verification credential
        doc_file = SimpleUploadedFile("license.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        self.client.post(
            reverse("doctors:upload_doc"),
            {"doc_type": DoctorVerificationDoc.DocumentType.LICENSE, "document_file": doc_file},
        )
        ver_doc = DoctorVerificationDoc.objects.get(doctor=doctor)

        # Unrelated patient cannot read credential doc
        self.client.force_login(self.patient_user)
        self.assertEqual(
            self.client.get(reverse("doctors:protected_doc", args=[ver_doc.id])).status_code, 404
        )

        # 4. Admin inspects doc and verifies doctor
        self.client.force_login(self.admin_user)
        doc_resp = self.client.get(reverse("doctors:protected_doc", args=[ver_doc.id]))
        self.assertEqual(doc_resp.status_code, 200)
        doc_resp.close()

        self.client.post(
            reverse("admin_app:decide_doctor_verification", args=[doctor.id]),
            {"decision": "verify"},
        )
        doctor.refresh_from_db()
        self.assertTrue(doctor.is_verified)
        self.assertTrue(Notification.objects.filter(recipient=self.doc_user).exists())
        self.assertEqual(len(mail.outbox), 1)

        # 5. Verified doctor now appears in search
        search_after = self.client.get(reverse("doctors:search"))
        self.assertContains(search_after, "Priya Sharma")

        # 6. Doctor publishes 2-hour window (30 min slots -> 4 slots)
        self.client.force_login(self.doc_user)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        self.client.post(
            reverse("doctors:create_availability"),
            {
                "available_date": tomorrow,
                "start_time": "09:00",
                "end_time": "11:00",
                "slot_duration_minutes": 30,
            },
        )
        self.assertEqual(AppointmentSlot.objects.filter(doctor=doctor).count(), 4)

    def test_admin_toggle_user_and_resolve_complaint(self):
        complaint = Complaint.objects.create(
            user=self.patient_user,
            name="Patient P11",
            email="patient_p11@example.com",
            message="Need help booking slot",
        )
        self.client.force_login(self.admin_user)
        self.client.post(reverse("admin_app:toggle_user_active", args=[self.patient_user.id]))
        self.patient_user.refresh_from_db()
        self.assertFalse(self.patient_user.is_active)

        self.client.post(
            reverse("admin_app:update_complaint", args=[complaint.id]),
            {"status": Complaint.Status.RESOLVED, "admin_response": "Issue resolved."},
        )
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, Complaint.Status.RESOLVED)
        self.assertEqual(complaint.admin_response, "Issue resolved.")
