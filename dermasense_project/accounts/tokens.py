"""Email verification token generator and dispatch helper."""

import logging
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Invalidates verification tokens once is_email_verified becomes True."""

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{timestamp}{user.is_email_verified}"


email_verification_token = EmailVerificationTokenGenerator()


def send_verification_email(request, user) -> bool:
    """Send an account activation link to the user's email address."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    verify_path = reverse("accounts:verify_email", kwargs={"uidb64": uid, "token": token})
    verify_url = request.build_absolute_uri(verify_path)

    message = render_to_string(
        "accounts/verify_email_email.txt",
        {"user": user, "verify_url": verify_url},
    )
    try:
        send_mail(
            subject="Verify Your DermaSense AI Email Address",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        return True
    except Exception as exc:
        logger.error(
            "SMTP send failed for %s (%s). Verify that EMAIL_HOST_USER and the 16-letter "
            "App Password in .env belong to the exact same Gmail account.",
            user.email,
            exc,
        )
        if settings.DEBUG:
            print(f"\n[DEV FALLBACK VERIFY LINK for {user.email}]: {verify_url}\n")
        return False
