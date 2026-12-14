from celery import shared_task
from django.utils import timezone

from common.enums import JobStatusChoices
from jobs.models import Job


@shared_task
def close_expired_jobs():
    return Job.objects.filter(
        status=JobStatusChoices.OPEN, deadline__lt=timezone.localdate()
    ).update(status=JobStatusChoices.CLOSED, updated_at=timezone.now())
