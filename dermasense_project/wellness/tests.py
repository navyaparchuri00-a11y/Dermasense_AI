"""Tests for Phase 13 GPS nearby doctor sorting, complaints, and notification inbox."""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from appointments.models import Notification
from doctors.models import DoctorProfile
from doctors.services import haversine_km
from wellness.models import Complaint

User = get_user_model()


class NearbyDoctorsContactNotificationsTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="p13@example.com",
            full_name="Phase13 Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        doc_near_u = User.objects.create_user(
            email="near_doc@example.com",
            full_name="Near Doctor",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        doc_far_u = User.objects.create_user(
            email="far_doc@example.com",
            full_name="Far Doctor",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.near_doc = DoctorProfile.objects.create(
            user=doc_near_u,
            medical_license_number="LIC-NEAR-1",
            qualifications="MBBS, MD",
            clinic_name="Near Clinic",
            clinic_address="Banjara Hills",
            city="Hyderabad",
            clinic_phone="+91 9000000001",
            latitude=Decimal("17.415600"),
            longitude=Decimal("78.434700"),
            consultation_fee=500,
            verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        )
        self.far_doc = DoctorProfile.objects.create(
            user=doc_far_u,
            medical_license_number="LIC-FAR-2",
            qualifications="MBBS, MD",
            clinic_name="Far Clinic",
            clinic_address="MG Road",
            city="Vijayawada",
            clinic_phone="+91 9000000002",
            latitude=Decimal("16.506200"),
            longitude=Decimal("80.648000"),
            consultation_fee=500,
            verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        )

    def test_gps_haversine_sorts_nearest_verified_doctor_first(self):
        dist = haversine_km(17.3850, 78.4867, 17.4156, 78.4347)
        self.assertLess(dist, 10.0)

        resp = self.client.get(reverse("doctors:search"), {"lat": "17.3850", "lng": "78.4867"})
        self.assertEqual(resp.status_code, 200)
        doctors = list(resp.context["doctors"])
        self.assertEqual(doctors[0].id, self.near_doc.id)
        self.assertEqual(doctors[1].id, self.far_doc.id)
        self.assertIsNotNone(doctors[0].distance_km)

    def test_contact_creates_real_complaint_and_notifications_mark_read(self):
        self.client.force_login(self.patient)
        resp = self.client.post(
            reverse("wellness:contact"),
            {
                "name": "Phase13 Patient",
                "email": "p13@example.com",
                "category": Complaint.Category.GENERAL,
                "subject": "GPS feedback",
                "message": "Nearby search works well.",
            },
        )
        self.assertRedirects(resp, reverse("wellness:contact"))
        self.assertEqual(Complaint.objects.filter(user=self.patient).count(), 1)

        Notification.objects.create(
            recipient=self.patient, title="Alert", message="Unread test alert"
        )
        inbox = self.client.get(reverse("appointments:notifications"))
        self.assertEqual(inbox.status_code, 200)
        self.assertContains(inbox, "Unread test alert")

        self.client.post(reverse("appointments:mark_read"))
        self.assertEqual(
            Notification.objects.filter(recipient=self.patient, is_read=False).count(), 0
        )



class MultilingualAssistantAndEnvironmentTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="p14@example.com",
            full_name="Phase14 Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )

    def test_assistant_english_telugu_and_safety_refusal(self):
        import json

        url = reverse("wellness:assistant_ask")
        # English educational query
        resp_en = self.client.post(
            url,
            data=json.dumps({"question": "What does Grad-CAM mean?", "language": "en"}),
            content_type="application/json",
        )
        self.assertEqual(resp_en.status_code, 200)
        self.assertIn("Grad-CAM", resp_en.json()["reply"])

        # Telugu educational query
        resp_te = self.client.post(
            url,
            data=json.dumps({"question": "acne tips", "language": "te"}),
            content_type="application/json",
        )
        self.assertEqual(resp_te.status_code, 200)
        self.assertIn("మొటిమ", resp_te.json()["reply"])

        # Prescription refusal in English and Telugu
        refuse_en = self.client.post(
            url,
            data=json.dumps({"question": "Please prescribe a steroid cream", "language": "en"}),
            content_type="application/json",
        )
        self.assertIn("cannot diagnose", refuse_en.json()["reply"])

        refuse_te = self.client.post(
            url,
            data=json.dumps({"question": "prescribe medicine", "language": "te"}),
            content_type="application/json",
        )
        self.assertIn("నిర్ధారణ", refuse_te.json()["reply"])

    def test_environmental_alerts_and_mocked_city_lookup(self):
        from unittest.mock import MagicMock, patch
        import json
        from wellness.services.environment import (
            build_environmental_skincare_alerts,
            fetch_environment_for_city,
        )

        alerts = build_environmental_skincare_alerts(uv_index=7.5, humidity=82, temperature_c=36.0)
        self.assertTrue(any("High UV Alert" in a for a in alerts))
        self.assertTrue(any("High Humidity" in a for a in alerts))
        self.assertTrue(any("Hot Weather" in a for a in alerts))

        geo_resp = MagicMock()
        geo_resp.__enter__.return_value.read.return_value = json.dumps(
            {"results": [{"name": "Hyderabad", "country": "India", "latitude": 17.38, "longitude": 78.48}]}
        ).encode("utf-8")
        weather_resp = MagicMock()
        weather_resp.__enter__.return_value.read.return_value = json.dumps(
            {"current": {"temperature_2m": 31.2, "relative_humidity_2m": 45, "uv_index": 6.4}}
        ).encode("utf-8")

        with patch("wellness.services.environment.urlopen", side_effect=[geo_resp, weather_resp]):
            data = fetch_environment_for_city("Hyderabad")
        self.assertTrue(data["available"])
        self.assertEqual(data["uv_index"], 6.4)
        self.assertTrue(any("High UV Alert" in a for a in data["alerts"]))


    def test_feedback_submission_admin_review_and_doctor_portal_routes(self):
        from wellness.models import Feedback

        self.client.force_login(self.patient)
        resp = self.client.post(
            reverse("wellness:feedback"),
            {
                "name": "Phase14 Patient",
                "email": "p14@example.com",
                "rating": 5,
                "comments": "Feels like a real mobile skin-care app!",
            },
        )
        self.assertRedirects(resp, reverse("wellness:feedback"))
        fb = Feedback.objects.get(user=self.patient)
        self.assertEqual(fb.rating, 5)
        self.assertFalse(fb.is_reviewed)

        admin_u = User.objects.create_user(
            email="admin_fb@example.com",
            full_name="Admin FB",
            password="Password!123",
            role=CustomUser.Role.ADMIN,
        )
        self.client.force_login(admin_u)
        self.assertEqual(self.client.get(reverse("admin_app:feedback_management")).status_code, 200)
        self.client.post(reverse("admin_app:mark_feedback_reviewed", args=[fb.id]))
        fb.refresh_from_db()
        self.assertTrue(fb.is_reviewed)

        # Dedicated doctor portal login/register pages load cleanly
        self.client.logout()
        self.assertEqual(self.client.get(reverse("doctor_portal:register")).status_code, 200)
        self.assertEqual(self.client.get(reverse("doctor_portal:login")).status_code, 200)
