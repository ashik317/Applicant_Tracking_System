from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from common.enums import InterviewStatusChoices, NotificationTypeChoices
from interviews.models import Interview
from interviews.services import notify_interview


@shared_task
def send_interview_reminders():
    """Remind everyone once, in the 24 hours before the interview."""
    now = timezone.now()
    with transaction.atomic():
        # Locked so that two overlapping runs cannot both send.
        interviews = list(
            Interview.objects
            .select_for_update(of=["self"], skip_locked=True)
            .select_related("application__candidate", "application__job__company")
            .filter(
                status=InterviewStatusChoices.SCHEDULED,
                reminder_sent_at__isnull=True,
                scheduled_at__gt=now,
                scheduled_at__lte=now + timedelta(hours=24),
            )
        )
        for interview in interviews:
            notify_interview(
                interview, NotificationTypeChoices.INTERVIEW_REMINDER, "Interview reminder"
            )
        Interview.objects.filter(pk__in=[i.pk for i in interviews]).update(
            reminder_sent_at=now
        )
    return len(interviews)
