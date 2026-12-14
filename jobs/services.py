from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from common.enums import (
    ApplicationStatusChoices,
    NotificationTypeChoices,
    StageTypeChoices,
)
from jobs.models import Application, ApplicationEvent
from notifications.services import notify


@transaction.atomic
def submit_application(*, job, candidate, **data):
    if Application.objects.filter(job=job, candidate=candidate).exists():
        raise ValidationError({"job": "You have already applied for this job."})
    stage = job.pipeline.stages.first()
    application = Application.objects.create(
        job=job, candidate=candidate, stage=stage, created_by=candidate, **data
    )
    ApplicationEvent.objects.create(
        application=application,
        to_stage=stage,
        status=application.status,
        created_by=candidate,
    )
    notify(
        [candidate],
        NotificationTypeChoices.APPLICATION_RECEIVED,
        f"Application received: {job.title}",
        f"{job.company} has received your application for {job.title}.",
        application=application,
    )
    notify(
        job.company.members.all(),
        NotificationTypeChoices.APPLICATION_RECEIVED,
        f"New application: {job.title}",
        f"{candidate.email} applied for {job.title}.",
        application=application,
    )
    return application


def _lock(application):
    return (
        Application.objects
        .select_for_update(of=["self"])
        .select_related("job__company", "job__pipeline", "stage", "candidate", "resume")
        .get(pk=application.pk)
    )


def _change(application, user, *, status, stage=None, note=""):
    from_stage = application.stage
    application.stage = stage or from_stage
    application.status = status
    application.closed_at = (
        None if status == ApplicationStatusChoices.ACTIVE else timezone.now()
    )
    application.updated_by = user
    application.save()
    ApplicationEvent.objects.create(
        application=application,
        from_stage=from_stage,
        to_stage=application.stage,
        status=status,
        note=note,
        created_by=user,
    )


@transaction.atomic
def move_application(application, stage, user, note=""):
    """Move to a stage. This also reopens a rejected application."""
    application = _lock(application)
    if application.status == ApplicationStatusChoices.WITHDRAWN:
        raise ValidationError("The candidate has withdrawn this application.")
    if stage.pipeline_id != application.job.pipeline_id:
        raise ValidationError({"stage": "This stage is not in the job's pipeline."})
    if (
        stage.pk == application.stage_id
        and application.status != ApplicationStatusChoices.REJECTED
    ):
        raise ValidationError({"stage": "The application is already in this stage."})

    hired = stage.stage_type == StageTypeChoices.HIRED
    status = ApplicationStatusChoices.HIRED if hired else ApplicationStatusChoices.ACTIVE
    _change(application, user, status=status, stage=stage, note=note)
    job = application.job
    notify(
        [application.candidate],
        NotificationTypeChoices.APPLICATION_UPDATED,
        f"Application update: {job.title}",
        f"Your application for {job.title} at {job.company} is now at: {stage.name}.",
        application=application,
    )
    return application


@transaction.atomic
def reject_application(application, user, note=""):
    """Reject, keeping the stage so reports show where candidates drop out."""
    application = _lock(application)
    if application.status != ApplicationStatusChoices.ACTIVE:
        raise ValidationError("Only an active application can be rejected.")
    _change(application, user, status=ApplicationStatusChoices.REJECTED, note=note)
    job = application.job
    notify(
        [application.candidate],
        NotificationTypeChoices.APPLICATION_UPDATED,
        f"Application update: {job.title}",
        f"Thank you for your interest in {job.title} at {job.company}. "
        f"We will not be moving forward with your application.",
        application=application,
    )
    return application


@transaction.atomic
def withdraw_application(application, user):
    application = _lock(application)
    if application.status != ApplicationStatusChoices.ACTIVE:
        raise ValidationError("Only an active application can be withdrawn.")
    _change(application, user, status=ApplicationStatusChoices.WITHDRAWN)
    notify(
        application.job.company.members.all(),
        NotificationTypeChoices.APPLICATION_WITHDRAWN,
        f"Application withdrawn: {application.job.title}",
        f"{application.candidate.email} withdrew from {application.job.title}.",
        application=application,
    )
    return application
