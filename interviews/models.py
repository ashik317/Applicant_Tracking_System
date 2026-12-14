from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from common.enums import InterviewStatusChoices, InterviewTypeChoices
from common.models import CreatedAtUpdatedAtBaseModel
from jobs.models import Application


class Interview(CreatedAtUpdatedAtBaseModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="interviews"
    )
    title = models.CharField(max_length=200)
    interview_type = models.CharField(
        max_length=20,
        choices=InterviewTypeChoices.choices,
        default=InterviewTypeChoices.VIDEO,
    )
    scheduled_at = models.DateTimeField(db_index=True)
    duration_minutes = models.PositiveIntegerField(
        default=60, validators=[MinValueValidator(5), MaxValueValidator(480)]
    )
    ends_at = models.DateTimeField(editable=False)
    location = models.CharField(max_length=255, blank=True)
    meeting_link = models.URLField(blank=True)
    interviewers = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="interviews", blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=InterviewStatusChoices.choices,
        default=InterviewStatusChoices.SCHEDULED,
        db_index=True,
    )
    notes = models.TextField(blank=True, help_text="Internal; not shown to the candidate.")
    reminder_sent_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ("scheduled_at", "id")

    def save(self, *args, **kwargs):
        self.ends_at = self.scheduled_at + timedelta(minutes=self.duration_minutes)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} - {self.application}"
