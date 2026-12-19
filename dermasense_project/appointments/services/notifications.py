"""Notification dispatch helper for In-App, Email (real SMTP when configured), and SMS-log channels."""

import logging
from django.conf import settings
from django.core.mail import send_mail

from appointments.models import Notification

logger = logging.getLogger(__name__)


def notify_user(user, title: str, message: str, send_email: bool = True) -> None:
    """Create an in-app notification and dispatch real email + SMS log."""
    Notification.objects.create(
        recipient=user,
        title=title[:150],
        message=message,
        channel=Notification.Channel.IN_APP,
    )

    if send_email and user.email:
        try:
            send_mail(
                subject=f"DermaSense AI: {title}",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            Notification.objects.create(
                recipient=user,
                title=title[:150],
                message=message,
                channel=Notification.Channel.EMAIL,
            )
        except Exception as exc:
            logger.exception("Failed sending email notification to %s: %s", user.email, exc)

    profile = getattr(user, "profile", None)
    if profile and profile.phone:
        Notification.objects.create(
            recipient=user,
            title=title[:150],
            message=f"[SMS to {profile.phone}] {message}",
            channel=Notification.Channel.SMS,
        )
