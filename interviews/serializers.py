from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from common.enums import ApplicationStatusChoices, InterviewStatusChoices, UserRoleChoices
from interviews.models import Interview
from jobs.access import ManagedApplicationField


class InterviewSerializer(serializers.ModelSerializer):
    application = ManagedApplicationField()
    job_title = serializers.CharField(source="application.job.title", read_only=True)
    interviewers = serializers.SlugRelatedField(
        slug_field="alias",
        many=True,
        required=False,
        queryset=get_user_model().objects.filter(is_active=True),
        help_text="Members of the company, or admins.",
    )

    class Meta:
        model = Interview
        fields = [
            "alias",
            "application",
            "job_title",
            "title",
            "interview_type",
            "scheduled_at",
            "duration_minutes",
            "ends_at",
            "location",
            "meeting_link",
            "interviewers",
            "status",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["alias", "ends_at", "created_at", "updated_at"]

    def validate(self, attrs):
        def value(name, default=None):
            return attrs.get(name, getattr(self.instance, name, default))

        application = value("application")
        if self.instance and application != self.instance.application:
            raise serializers.ValidationError(
                {"application": "An interview cannot move to another application."}
            )
        if not self.instance and application.status != ApplicationStatusChoices.ACTIVE:
            raise serializers.ValidationError(
                {"application": "Only an active application can have interviews."}
            )

        start = value("scheduled_at")
        status = value("status", InterviewStatusChoices.SCHEDULED)
        moved = self.instance is None or start != self.instance.scheduled_at
        if moved and status == InterviewStatusChoices.SCHEDULED and start <= timezone.now():
            raise serializers.ValidationError({"scheduled_at": "Must be in the future."})

        if "interviewers" in attrs:
            interviewers = attrs["interviewers"]
            self._check_interviewers(interviewers, application.job.company)
        else:
            interviewers = list(self.instance.interviewers.all()) if self.instance else []
        if status == InterviewStatusChoices.SCHEDULED:
            self._check_conflicts(interviewers, start, value("duration_minutes", 60))
        return attrs

    def _check_interviewers(self, interviewers, company):
        allowed = set(
            get_user_model().objects
            .filter(pk__in=[user.pk for user in interviewers])
            .filter(
                Q(member_companies=company)
                | Q(user_type=UserRoleChoices.ADMIN)
                | Q(is_superuser=True)
            )
            .values_list("pk", flat=True)
        )
        if any(user.pk not in allowed for user in interviewers):
            raise serializers.ValidationError(
                {"interviewers": "Every interviewer must be a member of the company."}
            )

    def _check_conflicts(self, interviewers, start, minutes):
        overlapping = Interview.objects.filter(
            status=InterviewStatusChoices.SCHEDULED,
            interviewers__in=interviewers,
            scheduled_at__lt=start + timedelta(minutes=minutes),
            ends_at__gt=start,
        )
        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)
        if overlapping.exists():
            raise serializers.ValidationError(
                {"scheduled_at": "An interviewer already has an interview at this time."}
            )


class CandidateInterviewSerializer(serializers.ModelSerializer):
    """What the candidate sees: no notes and no interviewer contact details."""

    application = serializers.SlugRelatedField(slug_field="alias", read_only=True)
    job_title = serializers.CharField(source="application.job.title", read_only=True)

    class Meta:
        model = Interview
        fields = [
            "alias",
            "application",
            "job_title",
            "title",
            "interview_type",
            "scheduled_at",
            "duration_minutes",
            "ends_at",
            "location",
            "meeting_link",
            "status",
        ]
        read_only_fields = fields
