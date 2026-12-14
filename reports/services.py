import csv
from io import StringIO

from django.db.models import Avg, Count, F, Q
from django.utils import timezone

from common.enums import (
    ApplicationSourceChoices,
    ApplicationStatusChoices,
    InterviewStatusChoices,
    JobStatusChoices,
)
from interviews.models import Interview

IN_STAGE = [ApplicationStatusChoices.ACTIVE, ApplicationStatusChoices.HIRED]
DROPPED = [ApplicationStatusChoices.REJECTED, ApplicationStatusChoices.WITHDRAWN]


def count_by(queryset, field, choices):
    """Counts for every choice, including those with none."""
    counts = dict(queryset.order_by().values_list(field).annotate(Count("pk")))
    return {value: counts.get(value, 0) for value in choices.values}


def overview(applications, jobs):
    average = applications.filter(status=ApplicationStatusChoices.HIRED).aggregate(
        value=Avg(F("closed_at") - F("created_at"))
    )["value"]
    return {
        "applications": applications.count(),
        "applications_by_status": count_by(applications, "status", ApplicationStatusChoices),
        "applications_by_source": count_by(applications, "source", ApplicationSourceChoices),
        "average_days_to_hire": (
            round(average.total_seconds() / 86400, 1) if average is not None else None
        ),
        "jobs_by_status": count_by(jobs, "status", JobStatusChoices),
        "upcoming_interviews": Interview.objects.filter(
            application__in=applications,
            status=InterviewStatusChoices.SCHEDULED,
            scheduled_at__gte=timezone.now(),
        ).count(),
    }


def job_funnel(job):
    reached = dict(
        job.applications.order_by()
        .values_list("events__to_stage")
        .annotate(Count("pk", distinct=True))
    )
    stages = job.pipeline.stages.annotate(
        current=Count(
            "applications",
            filter=Q(applications__job=job, applications__status__in=IN_STAGE),
        ),
        dropped=Count(
            "applications",
            filter=Q(applications__job=job, applications__status__in=DROPPED),
        ),
    )
    return {
        "job": job.alias,
        "title": job.title,
        "applications": job.applications.count(),
        "stages": [
            {
                "alias": stage.alias,
                "name": stage.name,
                "stage_type": stage.stage_type,
                "current": stage.current,
                "reached": reached.get(stage.pk, 0),
                "dropped": stage.dropped,
            }
            for stage in stages
        ],
    }


def _safe_cell(value):
    """Candidates control some values; stop spreadsheets running them as formulas."""
    text = "" if value is None else str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def applications_csv(applications):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Application", "Company", "Job", "First name", "Last name", "Email", "Phone",
        "Stage", "Status", "Source", "Applied at", "Closed at",
    ])
    rows = applications.select_related("job__company", "candidate", "stage")
    for item in rows.iterator():
        closed = item.closed_at and timezone.localtime(item.closed_at).isoformat()
        writer.writerow(map(_safe_cell, [
            item.alias, item.job.company, item.job.title,
            item.candidate.first_name, item.candidate.last_name,
            item.candidate.email, item.candidate.phone,
            item.stage.name, item.status, item.source,
            timezone.localtime(item.created_at).isoformat(), closed,
        ]))
    return output.getvalue()
