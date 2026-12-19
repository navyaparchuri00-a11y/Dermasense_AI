"""Tests for Phase 7 database relationships, unique appointment codes, and constraints."""

from datetime import date, time
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase

from accounts.models import CustomUser
from appointments.models import Appointment, Notification
from doctors.models import AppointmentSlot, DoctorAvailability, DoctorProfile
from scanner.models import PredictionResult, Reminder, ScanHistory, SkinScan
from wellness.models import Complaint

User = get_user_model()


class DatabaseModelsAndConstraintsTest(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            email="db_patient@example.com",
            full_name="DB Patient",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.patient2 = User.objects.create_user(
            email="db_patient2@example.com",
            full_name="DB Patient 2",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.doc_user = User.objects.create_user(
            email="db_doc@example.com",
            full_name="Meera Nair",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doc_user,
            medical_license_number="TSMC-2026-9981",
            qualifications="MBBS, MD (Dermatology)",
            experience_years=7,
            clinic_name="ClearSkin Clinic",
            clinic_address="Road No 12, Banjara Hills",
            city="Hyderabad",
            clinic_phone="+91 9000011111",
            consultation_fee=600,
        )

    def test_unique_appointment_code_and_double_booking_constraint(self):
        slot = AppointmentSlot.objects.create(
            doctor=self.doctor,
            date=date(2026, 12, 20),
            start_time=time(10, 0),
            end_time=time(10, 30),
        )
        appt1 = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            slot=slot,
            status=Appointment.Status.CONFIRMED,
        )
        self.assertTrue(appt1.appointment_code.startswith("DSA-"))

        with self.assertRaises(IntegrityError):
            Appointment.objects.create(
                patient=self.patient2,
                doctor=self.doctor,
                slot=slot,
                status=Appointment.Status.PENDING,
            )

    def test_slot_time_check_constraint(self):
        with self.assertRaises(IntegrityError):
            DoctorAvailability.objects.create(
                doctor=self.doctor,
                available_date=date(2026, 12, 21),
                start_time=time(14, 0),
                end_time=time(13, 0),
            )

    def test_scan_prediction_history_and_complaint_relations(self):
        fake_img = SimpleUploadedFile("lesion.jpg", b"fake-jpeg-bytes", content_type="image/jpeg")
        scan = SkinScan.objects.create(user=self.patient, image=fake_img, body_site="Cheek")
        pred = PredictionResult.objects.create(
            scan=scan,
            predicted_class="Acne_Vulgaris",
            confidence_score=0.88,
            all_probabilities={"Acne_Vulgaris": 0.88},
        )
        history = ScanHistory.objects.create(user=self.patient, scan=scan, user_notes="First scan")
        reminder = Reminder.objects.create(
            user=self.patient,
            scan=scan,
            title="Check progress",
            remind_at="2026-12-27 10:00:00+05:30",
        )
        notif = Notification.objects.create(
            recipient=self.patient, title="Scan Saved", message="Recorded"
        )
        complaint = Complaint.objects.create(
            user=self.patient,
            name="DB Patient",
            email="db_patient@example.com",
            message="Test support inquiry",
        )

        self.assertEqual(pred.confidence_pct, 88.0)
        self.assertEqual(history.scan_id, scan.id)
        self.assertEqual(reminder.scan_id, scan.id)
        self.assertFalse(notif.is_read)
        self.assertEqual(complaint.status, Complaint.Status.OPEN)

        # Deleting scan cascades to prediction & history and cleans file cleanly
        scan_id = scan.id
        scan.delete()
        self.assertFalse(PredictionResult.objects.filter(scan_id=scan_id).exists())
        self.assertFalse(ScanHistory.objects.filter(scan_id=scan_id).exists())



class TwoSidedAppointmentBookingFlowTest(TestCase):
    def setUp(self):
        self.patient1 = User.objects.create_user(
            email="book_p1@example.com",
            full_name="Patient One",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.patient2 = User.objects.create_user(
            email="book_p2@example.com",
            full_name="Patient Two",
            password="Password!123",
            role=CustomUser.Role.PATIENT,
        )
        self.doc_user = User.objects.create_user(
            email="book_doc@example.com",
            full_name="Rohan Verma",
            password="Password!123",
            role=CustomUser.Role.DOCTOR,
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doc_user,
            medical_license_number="TSMC-BOOK-001",
            qualifications="MBBS, MD",
            experience_years=8,
            clinic_name="DermaCare",
            clinic_address="Jubilee Hills",
            city="Hyderabad",
            clinic_phone="+91 9876500001",
            consultation_fee=700,
            verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        )
        from datetime import timedelta

        self.future_date = date.today() + timedelta(days=2)
        self.slot = AppointmentSlot.objects.create(
            doctor=self.doctor,
            date=self.future_date,
            start_time=time(11, 0),
            end_time=time(11, 30),
        )

    def test_booking_prevents_double_booking_and_supports_accept_cancel_reschedule(self):
        from django.core import mail
        from django.urls import reverse

        # Patient 1 books the slot
        self.client.force_login(self.patient1)
        resp = self.client.post(
            reverse("appointments:book"),
            {"doctor_id": self.doctor.id, "slot_id": self.slot.id, "notes": "Skin rash check"},
        )
        self.assertRedirects(resp, reverse("appointments:history"))
        appt = Appointment.objects.get(patient=self.patient1)
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.is_booked)
        self.assertEqual(appt.status, Appointment.Status.PENDING)
        self.assertGreaterEqual(len(mail.outbox), 2)

        # Patient 2 attempts to double-book the exact same slot -> blocked cleanly
        self.client.force_login(self.patient2)
        self.client.post(
            reverse("appointments:book"),
            {"doctor_id": self.doctor.id, "slot_id": self.slot.id, "notes": "Second attempt"},
        )
        self.assertEqual(Appointment.objects.filter(slot=self.slot).count(), 1)

        # Doctor confirms the booking
        self.client.force_login(self.doc_user)
        self.client.post(
            reverse("appointments:doctor_action", args=[appt.id]),
            {"action": "confirm", "doctor_notes": "Bring prior test reports."},
        )
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.CONFIRMED)

        # Patient 1 requests reschedule
        self.client.force_login(self.patient1)
        self.client.post(
            reverse("appointments:reschedule", args=[appt.id]),
            {"reschedule_note": "Can we move to evening?"},
        )
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.RESCHEDULE_REQUESTED)

        # Patient 1 cancels -> slot is freed and Patient 2 can now book it!
        self.client.post(reverse("appointments:cancel", args=[appt.id]))
        appt.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.CANCELLED)
        self.assertFalse(self.slot.is_booked)

        self.client.force_login(self.patient2)
        self.client.post(
            reverse("appointments:book"),
            {"doctor_id": self.doctor.id, "slot_id": self.slot.id, "notes": "Now available"},
        )
        self.assertEqual(
            Appointment.objects.filter(patient=self.patient2, status=Appointment.Status.PENDING).count(),
            1,
        )
