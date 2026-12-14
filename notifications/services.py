from django.db import transaction

from notifications.models import Notification
from notifications.tasks import send_email


def queue_email(recipient, subject, message):
    """
    Email once the current transaction commits. `robust` logs a broker failure
    instead of failing a request whose data is already saved.
    """
    subject = " ".join(subject.split())  # a newline in a subject is an error
    transaction.on_commit(
        lambda: send_email.delay(recipient, subject, message), robust=True
    )


def notify(recipients, notification_type, title, message, application=None):
    """Give each recipient an in-app notification and an email."""
    for recipient in recipients:
        if not recipient.is_active:
            continue
        Notification.objects.create(
            recipient=recipient,
            notification_type=notification_type,
            title=title,
            message=message,
            application=application,
        )
        queue_email(recipient.email, title, message)
