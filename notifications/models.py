from django.conf import settings
from django.db import models

from common.enums import NotificationTypeChoices
from common.models import CreatedAtUpdatedAtBaseModel


class Notification(CreatedAtUpdatedAtBaseModel):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    notification_type = models.CharField(
        max_length=40, choices=NotificationTypeChoices.choices
    )
    title = models.CharField(max_length=400)
    message = models.TextField()
    application = models.ForeignKey(
        "jobs.Application",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    read_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.recipient.email}: {self.title}"
