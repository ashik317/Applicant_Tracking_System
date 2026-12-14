from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import SAFE_METHODS, BasePermission

from common.permissions import IsRecruiterOrAdmin, is_admin
from common.views import AuditMixin
from jobs.access import managed_applications
from scorecards.models import Scorecard
from scorecards.serializers import ScorecardSerializer


class IsReviewerOrReadOnly(BasePermission):
    message = "Only the reviewer can change a scorecard."

    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or obj.reviewer_id == request.user.pk
            or is_admin(request.user)
        )


class ScorecardViewMixin(AuditMixin):
    permission_classes = [IsRecruiterOrAdmin, IsReviewerOrReadOnly]
    serializer_class = ScorecardSerializer
    queryset = Scorecard.objects.select_related(
        "application", "interview", "reviewer"
    ).prefetch_related("criteria")

    def get_queryset(self):
        return super().get_queryset().filter(
            application__in=managed_applications(self.request.user)
        )


class ScorecardListCreateAPIView(ScorecardViewMixin, ListCreateAPIView):
    filterset_fields = [
        "application__alias",
        "application__job__alias",
        "interview__alias",
        "reviewer__alias",
        "recommendation",
    ]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, reviewer=self.request.user)


class ScorecardRetrieveUpdateDestroyAPIView(ScorecardViewMixin, RetrieveUpdateDestroyAPIView):
    lookup_field = "alias"
