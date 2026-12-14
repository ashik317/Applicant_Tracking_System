from django.utils import timezone

from common.enums import InterviewStatusChoices, NotificationTypeChoices
from notifications.services import notify


def notify_interview(interview, notification_type, headline):
    """Tell the candidate and the interviewers. Internal notes are never included."""
    job = interview.application.job
    when = timezone.localtime(interview.scheduled_at).strftime("%d %b %Y, %I:%M %p %Z")
    lines = [
        f"{interview.title} for {job.title} at {job.company}",
        f"When: {when} ({interview.duration_minutes} minutes)",
        f"Type: {interview.get_interview_type_display()}",
    ]
    if interview.location:
        lines.append(f"Location: {interview.location}")
    if interview.meeting_link:
        lines.append(f"Link: {interview.meeting_link}")
    notify(
        [interview.application.candidate, *interview.interviewers.all()],
        notification_type,
        f"{headline}: {job.title}",
        "\n".join(lines),
        application=interview.application,
    )


def announce_created(interview):
    notify_interview(
        interview, NotificationTypeChoices.INTERVIEW_SCHEDULED, "Interview scheduled"
    )


def announce_changes(interview, previous):
    """`previous` holds the old values of the fields that people act on."""
    if interview.status == InterviewStatusChoices.CANCELLED:
        if previous["status"] != InterviewStatusChoices.CANCELLED:
            notify_interview(
                interview, NotificationTypeChoices.INTERVIEW_CANCELLED, "Interview cancelled"
            )
    elif interview.status == InterviewStatusChoices.SCHEDULED and any(
        getattr(interview, field) != value for field, value in previous.items()
    ):
        notify_interview(
            interview, NotificationTypeChoices.INTERVIEW_UPDATED, "Interview updated"
        )
