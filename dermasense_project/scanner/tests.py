"""Tests for frontend routes, OpenCV quality checks, and real .keras CNN integration."""

import base64
import cv2
import numpy as np
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from scanner.models import PredictionResult, ScanHistory, SkinScan
from scanner.services.image_quality import evaluate_image_quality

User = get_user_model()


class FrontendRoutesTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="patient_ui@example.com",
            full_name="Patient UI",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.doctor = User.objects.create_user(
            email="doctor_ui@example.com",
            full_name="Doctor UI",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.admin = User.objects.create_user(
            email="admin_ui@example.com",
            full_name="Admin UI",
            password="Password!123",
            role=CustomUser.Role.ADMIN,
        )

    def test_public_pages_return_200(self):
        public_urls = [
            reverse("home"),
            reverse("about"),
            reverse("accounts:register"),
            reverse("accounts:login"),
            reverse("accounts:password_reset"),
            reverse("scanner:recommendations"),
            reverse("doctors:search"),
            reverse("doctors:detail_preview"),
            reverse("wellness:contact"),
        ]
        for url in public_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed for {url}")

    def test_patient_pages_return_200_when_authenticated(self):
        self.client.force_login(self.patient)
        patient_urls = [
            reverse("accounts:profile"),
            reverse("scanner:dashboard"),
            reverse("scanner:upload"),
            reverse("scanner:live_scan"),
            reverse("scanner:results_preview"),
            reverse("scanner:gradcam_preview"),
            reverse("scanner:history"),
            reverse("scanner:compare"),
            reverse("appointments:book"),
            reverse("appointments:history"),
        ]
        for url in patient_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed for {url}")

    def test_doctor_and_admin_dashboards_enforced(self):
        self.client.force_login(self.patient)
        self.assertEqual(self.client.get(reverse("doctors:dashboard")).status_code, 302)
        self.assertEqual(self.client.get(reverse("adminpanel:dashboard")).status_code, 302)

        self.client.force_login(self.doctor)
        self.assertEqual(self.client.get(reverse("doctors:dashboard")).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("adminpanel:dashboard"), follow=True).status_code, 200
        )



class AIModelIntegrationTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="ai_patient@example.com",
            full_name="AI Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.other_patient = User.objects.create_user(
            email="other_patient@example.com",
            full_name="Other Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )

    def tearDown(self):
        for scan in SkinScan.objects.all():
            scan.delete()

    @staticmethod
    def _make_sharp_jpeg_bytes() -> bytes:
        rng = np.random.default_rng(42)
        img = rng.integers(80, 190, size=(240, 240, 3), dtype=np.uint8)
        cv2.circle(img, (120, 120), 45, (40, 70, 160), -1)
        ok, buf = cv2.imencode(".jpg", img)
        assert ok
        return buf.tobytes()

    @staticmethod
    def _make_blurry_dark_jpeg_bytes() -> bytes:
        img = np.full((240, 240, 3), 15, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", img)
        assert ok
        return buf.tobytes()

    def test_quality_gate_rejects_blurry_dark_and_invalid_bytes(self):
        bad_report, _ = evaluate_image_quality(b"not-an-image")
        self.assertFalse(bad_report.is_valid)

        blurry_report, _ = evaluate_image_quality(self._make_blurry_dark_jpeg_bytes())
        self.assertFalse(blurry_report.is_valid)
        self.assertGreaterEqual(len(blurry_report.issues), 1)

    def test_upload_runs_real_keras_prediction_and_protects_image(self):
        self.client.force_login(self.patient)
        sharp_bytes = self._make_sharp_jpeg_bytes()
        upload_file = SimpleUploadedFile("skin.jpg", sharp_bytes, content_type="image/jpeg")

        resp = self.client.post(
            reverse("scanner:upload"),
            {"image": upload_file, "body_site": "Forearm"},
        )
        self.assertEqual(resp.status_code, 302)

        scan = SkinScan.objects.get(user=self.patient)
        self.assertTrue(scan.quality_passed)
        self.assertTrue(PredictionResult.objects.filter(scan=scan).exists())
        self.assertTrue(ScanHistory.objects.filter(scan=scan).exists())
        self.assertTrue(bool(scan.prediction.gradcam_heatmap.name))
        self.assertTrue(bool(scan.prediction.gradcam_overlay.name))
        self.assertIn("Grad-CAM", scan.prediction.gradcam_explanation)

        # Owner can view results, telemetry, PDF hub, Grad-CAM page, & all 3 protected images
        res_page = self.client.get(reverse("scanner:results", args=[scan.id]))
        self.assertEqual(res_page.status_code, 200)
        self.assertContains(res_page, "OpenCV Skin Image Analysis Telemetry")
        self.assertContains(res_page, "Redness / Erythema Index")
        pdf_hub = self.client.get(reverse("scanner:pdf_hub"))
        self.assertEqual(pdf_hub.status_code, 200)
        self.assertContains(pdf_hub, f"#{scan.id}")
        gradcam_page = self.client.get(reverse("scanner:gradcam", args=[scan.id]))
        self.assertEqual(gradcam_page.status_code, 200)
        for kind in ("original", "heatmap", "overlay"):
            img_resp = self.client.get(reverse("scanner:protected_image", args=[scan.id, kind]))
            self.assertEqual(img_resp.status_code, 200, f"Failed protected_image kind={kind}")
            img_resp.close()

        # Another patient cannot access someone else's skin image
        self.client.force_login(self.other_patient)
        denied_resp = self.client.get(reverse("scanner:protected_image", args=[scan.id, "original"]))
        self.assertEqual(denied_resp.status_code, 404)

    def test_live_camera_base64_scan_works(self):
        self.client.force_login(self.patient)
        sharp_bytes = self._make_sharp_jpeg_bytes()
        b64 = base64.b64encode(sharp_bytes).decode("ascii")
        resp = self.client.post(
            reverse("scanner:live_scan"),
            {"captured_image_data": f"data:image/jpeg;base64,{b64}", "body_site": "Cheek"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(SkinScan.objects.filter(user=self.patient, source=SkinScan.Source.CAMERA).count(), 1)



class UserAndAdminApplicationsTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="ua_patient@example.com",
            full_name="UA Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.admin = User.objects.create_user(
            email="aa_admin@example.com",
            full_name="AA Admin",
            password="Password!123",
            role=CustomUser.Role.ADMIN,
        )

    def test_user_application_and_admin_application_routes(self):
        self.assertEqual(self.client.get(reverse("user_app:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("user_app:about")).status_code, 200)
        self.assertEqual(self.client.get(reverse("user_app:forgot_password")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_app:admin_login")).status_code, 200)

        self.client.force_login(self.patient)
        for name in [
            "user_app:dashboard",
            "user_app:upload_image",
            "user_app:scan_history",
            "user_app:gradcam",
            "user_app:pdf_reports",
            "user_app:contact",
            "user_app:feedback",
        ]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

        self.client.force_login(self.admin)
        for name in [
            "admin_app:admin_dashboard",
            "admin_app:manage_users",
            "admin_app:manage_doctors",
            "admin_app:verify_doctors",
            "admin_app:manage_appointments",
            "admin_app:manage_complaints",
            "admin_app:feedback_management",
            "admin_app:reports",
            "admin_app:manage_platform_info",
        ]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

        # Admin edits Platform Information and exports CSV report
        resp = self.client.post(
            reverse("admin_app:manage_platform_info"),
            {
                "site_name": "DermaSense AI",
                "safety_banner_text": "Educational only safety banner updated.",
                "support_email": "helpdesk@dermasense.test",
                "support_phone": "+91-999-888-7777",
                "support_hours": "Mon-Fri 9-5",
                "about_mission": "Updated mission statement.",
                "maintenance_notice": "Scheduled QA check tonight.",
            },
        )
        self.assertEqual(resp.status_code, 302)
        contact_html = self.client.get(reverse("wellness:contact")).content.decode("utf-8")
        self.assertIn("helpdesk@dermasense.test", contact_html)
        self.assertIn("Scheduled QA check tonight.", contact_html)

        csv_resp = self.client.get(reverse("admin_app:reports") + "?export=csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp["Content-Type"], "text/csv")

        doctor_user = User.objects.create_user(
            email="ua_doc@example.com",
            full_name="UA Doctor",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.client.force_login(doctor_user)
        for tab in ["all", "requests", "confirmed", "history"]:
            self.assertEqual(
                self.client.get(reverse("doctors:dashboard") + f"?tab={tab}").status_code,
                200,
            )
        self.assertEqual(self.client.get(reverse("doctor_portal:requests")).status_code, 200)



class RecommendationsHistoryPdfReminderTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="p10@example.com",
            full_name="Phase10 Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.other = User.objects.create_user(
            email="p10_other@example.com",
            full_name="Other User",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )

    def tearDown(self):
        for scan in SkinScan.objects.all():
            scan.delete()

    def test_all_10_recommendations_and_pdf_and_delete_scan(self):
        from scanner.services.recommendations import list_all_recommendations

        self.assertEqual(len(list_all_recommendations()), 10)

        fake_img = SimpleUploadedFile(
            "spot.jpg",
            AIModelIntegrationTest._make_sharp_jpeg_bytes(),
            content_type="image/jpeg",
        )
        scan = SkinScan.objects.create(user=self.patient, image=fake_img, body_site="Arm")
        PredictionResult.objects.create(
            scan=scan,
            predicted_class="Eczema",
            confidence_score=0.81,
            all_probabilities={"Eczema": 0.81},
            gradcam_explanation="Test Grad-CAM summary (feature match 53.9% < 60% threshold & contrast).",
        )

        self.client.force_login(self.patient)
        rec_resp = self.client.get(reverse("scanner:recommendations_for_scan", args=[scan.id]))
        self.assertEqual(rec_resp.status_code, 200)
        self.assertContains(rec_resp, "Eczema")

        pdf_resp = self.client.get(reverse("scanner:download_pdf", args=[scan.id]))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

        # Other user cannot delete or download PDF
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("scanner:download_pdf", args=[scan.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("scanner:delete_scan", args=[scan.id])).status_code, 404)

        # Owner deletes scan permanently
        self.client.force_login(self.patient)
        del_resp = self.client.post(reverse("scanner:delete_scan", args=[scan.id]))
        self.assertRedirects(del_resp, reverse("scanner:history"))
        self.assertFalse(SkinScan.objects.filter(pk=scan.id).exists())

    def test_monitoring_reminder_crud(self):
        from scanner.models import Reminder

        self.client.force_login(self.patient)
        resp = self.client.post(
            reverse("scanner:create_reminder"),
            {"title": "Re-check mole", "remind_at": "2026-12-25T10:30"},
        )
        self.assertRedirects(resp, reverse("scanner:dashboard"))
        reminder = Reminder.objects.get(user=self.patient)
        self.assertFalse(reminder.is_completed)

        self.client.post(reverse("scanner:toggle_reminder", args=[reminder.id]))
        reminder.refresh_from_db()
        self.assertTrue(reminder.is_completed)

        self.client.post(reverse("scanner:delete_reminder", args=[reminder.id]))
        self.assertFalse(Reminder.objects.filter(pk=reminder.id).exists())


    def test_ood_centroids_flag_non_lesion_image_as_uncertain(self):
        from scanner.services.model_loader import predict_skin_image

        rng = np.random.default_rng(7)
        synthetic_bgr = rng.integers(90, 180, size=(240, 240, 3), dtype=np.uint8)
        result = predict_skin_image(synthetic_bgr)
        self.assertIsNotNone(result["ood_similarity"])
        self.assertTrue(result["is_uncertain"])
