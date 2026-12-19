"""Template context processor exposing unread notification counts."""

from .models import Notification


def unread_notifications(request):
    if request.user.is_authenticated:
        count = Notification.objects.filter(
            recipient=request.user, channel=Notification.Channel.IN_APP, is_read=False
        ).count()
        return {"unread_notifications_count": count}
    return {"unread_notifications_count": 0}
