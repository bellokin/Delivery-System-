from .models import Notification


def send_notification(user, title: str, message: str, notification_type: str = 'system'):
    """Create an in-app notification for the user."""
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type
    )
