import django_filters
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated

from common.permissions import ManagesCompanyOrReadOnly, is_admin, is_recruiter
from interviews import services
from interviews.models import Interview
from interviews.serializers import CandidateInterviewSerializer, InterviewSerializer
from jobs.access import managed_applications


class InterviewFilter(django_filters.FilterSet):
    application = django_filters.UUIDFilter(field_name="application__alias")
    job = django_filters.UUIDFilter(field_name="application__job__alias")
    interviewer = django_filters.UUIDFilter(field_name="interviewers__alias")
    scheduled = django_filters.IsoDateTimeFromToRangeFilter(field_name="scheduled_at")

    class Meta:
        model = Interview
        fields = ["status", "interview_type"]


class InterviewViewMixin:
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    company_attr = "application.job.company"
    queryset = Interview.objects.select_related(
        "application__job__company", "application__candidate"
    ).prefetch_related("interviewers")

    def is_staff_view(self):
        return is_recruiter(self.request.user) or is_admin(self.request.user)

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False) or self.is_staff_view():
            return InterviewSerializer
        return CandidateInterviewSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.is_staff_view():
            return queryset.filter(application__in=managed_applications(self.request.user))
        return queryset.filter(application__candidate_id=self.request.user.pk)


class InterviewListCreateAPIView(InterviewViewMixin, ListCreateAPIView):
    filterset_class = InterviewFilter
    ordering_fields = ["scheduled_at", "created_at"]

    def perform_create(self, serializer):
        services.announce_created(serializer.save(created_by=self.request.user))


class InterviewRetrieveUpdateDestroyAPIView(InterviewViewMixin, RetrieveUpdateDestroyAPIView):
    lookup_field = "alias"

    def perform_update(self, serializer):
        watched = ["status", "scheduled_at", "duration_minutes", "location", "meeting_link"]
        previous = {name: getattr(serializer.instance, name) for name in watched}
        extra = {"updated_by": self.request.user}
        new_start = serializer.validated_data.get("scheduled_at", previous["scheduled_at"])
        if new_start != previous["scheduled_at"]:
            extra["reminder_sent_at"] = None
        services.announce_changes(serializer.save(**extra), previous)
