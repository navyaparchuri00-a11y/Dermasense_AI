"""Tests for DermaSense AI authentication, email login, profiles, and role guards."""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import CustomUser, UserProfile

User = get_user_model()


class AuthenticationModuleTests(TestCase):
    def setUp(self):
        self.register_url = reverse("accounts:register")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.profile_url = reverse("accounts:profile")
        self.reset_url = reverse("accounts:password_reset")

    def test_register_requires_email_verification_before_login(self):
        import re

        response = self.client.post(
            self.register_url,
            {
                "full_name": "Ananya Rao",
                "email": "Ananya@Example.com",
                "role": CustomUser.Role.PATIENT,
                "password1": "StrongPass@123",
                "password2": "StrongPass@123",
            },
        )
        self.assertRedirects(response, reverse("accounts:verification_sent"))
        user = User.objects.get(email="ananya@example.com")
        self.assertEqual(user.full_name, "Ananya Rao")
        self.assertFalse(user.is_email_verified)
        self.assertTrue(UserProfile.objects.filter(user=user).exists())

        # Verification email was sent with signed link
        self.assertEqual(len(mail.outbox), 1)
        match = re.search(r"(/accounts/verify-email/[^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match)

        # Login is blocked until email is verified
        blocked_resp = self.client.post(
            self.login_url,
            {"email": "ananya@example.com", "password": "StrongPass@123"},
        )
        self.assertEqual(blocked_resp.status_code, 200)
        self.assertContains(blocked_resp, "verify your email address")

        # Clicking the verification link activates the account
        verify_resp = self.client.get(match.group(1))
        self.assertRedirects(verify_resp, self.login_url)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)

        # Now login succeeds
        ok_resp = self.client.post(
            self.login_url,
            {"email": "ananya@example.com", "password": "StrongPass@123"},
        )
        self.assertRedirects(ok_resp, reverse("accounts:post_login_redirect"), fetch_redirect_response=False)

    def test_resend_verification_email(self):
        User.objects.create_user(
            email="unverified@example.com",
            full_name="Unverified User",
            password="StrongPass@123",
            is_email_verified=False,
        )
        resp = self.client.post(
            reverse("accounts:resend_verification"),
            {"email": "unverified@example.com"},
        )
        self.assertRedirects(resp, reverse("accounts:verification_sent"))
        self.assertEqual(len(mail.outbox), 1)

    def test_email_login_and_wrong_password_rejected(self):
        User.objects.create_user(
            email="patient@example.com",
            full_name="Test Patient",
            password="ValidPassword!99",
        )
        bad_resp = self.client.post(
            self.login_url,
            {"email": "patient@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "Invalid email or password.")

        good_resp = self.client.post(
            self.login_url,
            {"email": "PATIENT@example.com", "password": "ValidPassword!99"},
        )
        self.assertRedirects(good_resp, reverse("accounts:post_login_redirect"), fetch_redirect_response=False)

    def test_profile_requires_login_and_updates_fields(self):
        anon_resp = self.client.get(self.profile_url)
        self.assertEqual(anon_resp.status_code, 302)

        user = User.objects.create_user(
            email="kiran@example.com",
            full_name="Kiran Kumar",
            password="SecurePass!456",
        )
        self.client.force_login(user)
        update_resp = self.client.post(
            self.profile_url,
            {
                "full_name": "Kiran K.",
                "phone": "+91 9876543210",
                "city": "Hyderabad",
                "state": "Telangana",
                "preferred_language": "te",
                "gender": UserProfile.Gender.MALE,
                "skin_type": "Combination",
            },
        )
        self.assertRedirects(update_resp, self.profile_url)
        user.refresh_from_db()
        user.profile.refresh_from_db()
        self.assertEqual(user.full_name, "Kiran K.")
        self.assertEqual(user.profile.city, "Hyderabad")
        self.assertEqual(user.profile.preferred_language, "te")

    def test_password_reset_sends_email(self):
        User.objects.create_user(
            email="reset@example.com",
            full_name="Reset User",
            password="OldPassword!123",
        )
        response = self.client.post(self.reset_url, {"email": "reset@example.com"})
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("password-reset-confirm", mail.outbox[0].body)

    def test_logout_post_logs_out_user(self):
        user = User.objects.create_user(
            email="logout@example.com",
            full_name="Logout User",
            password="Password!789",
        )
        self.client.force_login(user)
        response = self.client.post(self.logout_url)
        self.assertRedirects(response, self.login_url)


    def test_google_oauth_unconfigured_redirects_safely(self):
        from django.test import override_settings

        with override_settings(GOOGLE_OAUTH_CLIENT_ID="", GOOGLE_OAUTH_CLIENT_SECRET=""):
            resp = self.client.get(reverse("accounts:google_login"))
            self.assertRedirects(resp, self.login_url)

    def test_google_oauth_login_and_callback_creates_verified_user(self):
        from unittest.mock import patch
        from django.test import override_settings

        with override_settings(
            GOOGLE_OAUTH_CLIENT_ID="test-client-id",
            GOOGLE_OAUTH_CLIENT_SECRET="test-secret",
        ):
            start_resp = self.client.get(reverse("accounts:google_login") + "?role=PATIENT")
            self.assertEqual(start_resp.status_code, 302)
            self.assertIn("accounts.google.com/o/oauth2/v2/auth", start_resp["Location"])

            state = self.client.session["google_oauth_state"]
            with patch(
                "accounts.views.fetch_google_user_profile",
                return_value={
                    "email": "GoogleUser@Gmail.com",
                    "email_verified": True,
                    "name": "Google User",
                },
            ):
                cb_resp = self.client.get(
                    reverse("accounts:google_callback"),
                    {"state": state, "code": "mock-auth-code"},
                )
            self.assertRedirects(
                cb_resp, reverse("accounts:post_login_redirect"), fetch_redirect_response=False
            )
            user = User.objects.get(email="googleuser@gmail.com")
            self.assertTrue(user.is_email_verified)
            self.assertEqual(user.full_name, "Google User")
            self.assertEqual(user.role, CustomUser.Role.PATIENT)
