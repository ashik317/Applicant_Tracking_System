from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.enums import (
    ApplicationSourceChoices,
    ApplicationStatusChoices,
    EmploymentTypeChoices,
    ExperienceLevelChoices,
    JobStatusChoices,
    RemoteOptionChoices,
)
from common.models import CreatedAtUpdatedAtBaseModel
from companies.models import Company, Department
from files.models import CandidateFile
from workflows.models import Pipeline, Stage


class JobQuerySet(models.QuerySet):
    def accepting(self):
        """Open jobs whose deadline, if any, has not passed."""
        return self.filter(
            Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()),
            status=JobStatusChoices.OPEN,
        )


class Job(CreatedAtUpdatedAtBaseModel):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="jobs"
    )
    pipeline = models.ForeignKey(Pipeline, on_delete=models.RESTRICT, related_name="jobs")
    title = models.CharField(max_length=255, db_index=True)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    skills = ArrayField(models.CharField(max_length=50), default=list, blank=True)
    location = models.CharField(max_length=255, blank=True)
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentTypeChoices.choices,
        default=EmploymentTypeChoices.FULL_TIME,
    )
    experience_level = models.CharField(
        max_length=20,
        choices=ExperienceLevelChoices.choices,
        default=ExperienceLevelChoices.MID,
    )
    remote_option = models.CharField(
        max_length=20,
        choices=RemoteOptionChoices.choices,
        default=RemoteOptionChoices.ONSITE,
    )
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="BDT")
    vacancies = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=JobStatusChoices.choices,
        default=JobStatusChoices.DRAFT,
        db_index=True,
    )
    deadline = models.DateField(
        null=True, blank=True, help_text="Last day on which applications are accepted."
    )
    published_at = models.DateTimeField(null=True, blank=True, editable=False)

    objects = JobQuerySet.as_manager()

    def clean(self):
        errors = {}
        if self.salary_min is not None and self.salary_min < 0:
            errors["salary_min"] = "Cannot be negative."
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            errors["salary_max"] = "Must be at least the minimum salary."
        if self.department_id and self.department.company_id != self.company_id:
            errors["department"] = "The department belongs to another company."
        if self.pipeline_id and self.pipeline.company_id != self.company_id:
            errors["pipeline"] = "The pipeline belongs to another company."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.status == JobStatusChoices.OPEN and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def is_accepting(self):
        return self.status == JobStatusChoices.OPEN and (
            self.deadline is None or self.deadline >= timezone.localdate()
        )

    def __str__(self):
        return self.title


class Application(CreatedAtUpdatedAtBaseModel):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    # RESTRICT: a submitted resume stays, unless the candidate's account is deleted.
    resume = models.ForeignKey(
        CandidateFile, on_delete=models.RESTRICT, related_name="applications"
    )
    cover_letter = models.TextField(blank=True)
    source = models.CharField(
        max_length=20,
        choices=ApplicationSourceChoices.choices,
        default=ApplicationSourceChoices.PORTAL,
    )
    stage = models.ForeignKey(Stage, on_delete=models.RESTRICT, related_name="applications")
    status = models.CharField(
        max_length=20,
        choices=ApplicationStatusChoices.choices,
        default=ApplicationStatusChoices.ACTIVE,
        db_index=True,
    )
    closed_at = models.DateTimeField(
        null=True, blank=True, editable=False, help_text="When it was hired, rejected or withdrawn."
    )

    class Meta(CreatedAtUpdatedAtBaseModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["job", "candidate"], name="one_application_per_job"
            ),
        ]

    def __str__(self):
        return f"{self.candidate.email} - {self.job.title}"


class ApplicationEvent(CreatedAtUpdatedAtBaseModel):
    """One entry per change of stage or status; `created_by` made the change."""

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="events")
    from_stage = models.ForeignKey(
        Stage, on_delete=models.RESTRICT, null=True, blank=True, related_name="+"
    )
    to_stage = models.ForeignKey(Stage, on_delete=models.RESTRICT, related_name="+")
    status = models.CharField(max_length=20, choices=ApplicationStatusChoices.choices)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ("created_at", "id")

    def __str__(self):
        return f"{self.application}: {self.to_stage} ({self.status})"
