from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework.generics import (
    GenericAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.permissions import IsCandidate, IsRecruiterOrAdmin, ManagesCompanyOrReadOnly
from common.views import AuditMixin
from companies.models import Company
from jobs import services
from jobs.access import managed_applications, visible_applications
from jobs.filters import JobFilter
from jobs.models import Application, ApplicationEvent, Job
from jobs.serializers import (
    ApplicationEventSerializer,
    ApplicationSerializer,
    JobSerializer,
    MoveApplicationSerializer,
    NoteSerializer,
)


class JobViewMixin(AuditMixin):
    """Anyone can browse open jobs; drafts and closed jobs show only to the company."""

    permission_classes = [ManagesCompanyOrReadOnly]
    serializer_class = JobSerializer

    def get_queryset(self):
        return Job.objects.filter(
            Q(pk__in=Job.objects.accepting().values("pk"))
            | Q(company__in=Company.objects.managed_by(self.request.user))
        ).select_related("company", "department", "pipeline")


class JobListCreateAPIView(JobViewMixin, ListCreateAPIView):
    filterset_class = JobFilter
    search_fields = ["title", "description", "company__company_name", "location"]
    ordering_fields = ["published_at", "created_at", "deadline", "salary_min", "salary_max"]


class JobRetrieveUpdateDestroyAPIView(JobViewMixin, RetrieveUpdateDestroyAPIView):
    lookup_field = "alias"


class ApplicationViewMixin:
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        return visible_applications(self.request.user).select_related(
            "job__company", "candidate", "resume", "stage"
        )


class ApplicationListCreateAPIView(ApplicationViewMixin, ListCreateAPIView):
    filterset_fields = ["job__alias", "job__company__alias", "stage__alias", "status", "source"]
    search_fields = [
        "job__title", "candidate__email", "candidate__first_name", "candidate__last_name",
    ]
    ordering_fields = ["created_at", "updated_at"]

    def get_permissions(self):
        return [IsCandidate()] if self.request.method == "POST" else [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.instance = services.submit_application(
            candidate=self.request.user, **serializer.validated_data
        )


class ApplicationRetrieveAPIView(ApplicationViewMixin, RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    lookup_field = "alias"


class ApplicationEventListAPIView(ListAPIView):
    """Stage and status history, including internal notes."""

    permission_classes = [IsRecruiterOrAdmin]
    serializer_class = ApplicationEventSerializer
    queryset = ApplicationEvent.objects.select_related("from_stage", "to_stage", "created_by")

    def get_queryset(self):
        return super().get_queryset().filter(
            application__in=managed_applications(self.request.user),
            application__alias=self.kwargs["alias"],
        )


class ApplicationActionAPIView(GenericAPIView):
    """Base for the POST actions that change an application."""

    lookup_field = "alias"
    permission_classes = [IsRecruiterOrAdmin]
    serializer_class = NoteSerializer
    queryset = Application.objects.all()
    filter_backends = []

    def get_queryset(self):
        return managed_applications(self.request.user)

    def act(self, application, data):
        raise NotImplementedError

    @extend_schema(responses=ApplicationSerializer)
    def post(self, request, alias):
        application = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = self.act(application, serializer.validated_data)
        return Response(
            ApplicationSerializer(application, context=self.get_serializer_context()).data
        )


class ApplicationMoveAPIView(ApplicationActionAPIView):
    serializer_class = MoveApplicationSerializer

    def act(self, application, data):
        return services.move_application(
            application, data["stage"], self.request.user, data["note"]
        )


class ApplicationRejectAPIView(ApplicationActionAPIView):
    def act(self, application, data):
        return services.reject_application(application, self.request.user, data["note"])


class ApplicationWithdrawAPIView(ApplicationActionAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Application.objects.filter(candidate=self.request.user)

    @extend_schema(request=None, responses=ApplicationSerializer)
    def post(self, request, alias):
        return super().post(request, alias)

    def act(self, application, data):
        return services.withdraw_application(application, self.request.user)
