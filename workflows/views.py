from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView

from common.permissions import IsRecruiterOrAdmin
from common.views import AuditMixin
from companies.models import Company
from workflows.models import Pipeline, Stage
from workflows.serializers import PipelineSerializer, StageSerializer


class PipelineViewMixin(AuditMixin):
    permission_classes = [IsRecruiterOrAdmin]
    serializer_class = PipelineSerializer

    def get_queryset(self):
        return (
            Pipeline.objects
            .filter(company__in=Company.objects.managed_by(self.request.user))
            .select_related("company")
            .prefetch_related("stages")
        )


class PipelineListCreateAPIView(PipelineViewMixin, ListCreateAPIView):
    filterset_fields = ["company__alias", "is_default"]
    search_fields = ["name"]


class PipelineRetrieveUpdateDestroyAPIView(PipelineViewMixin, RetrieveUpdateDestroyAPIView):
    lookup_field = "alias"


class StageViewMixin(AuditMixin):
    permission_classes = [IsRecruiterOrAdmin]
    serializer_class = StageSerializer

    def get_queryset(self):
        companies = Company.objects.managed_by(self.request.user)
        return Stage.objects.filter(pipeline__company__in=companies).select_related("pipeline")


class StageListCreateAPIView(StageViewMixin, ListCreateAPIView):
    filterset_fields = ["pipeline__alias", "stage_type"]


class StageRetrieveUpdateDestroyAPIView(StageViewMixin, RetrieveUpdateDestroyAPIView):
    lookup_field = "alias"

    def perform_destroy(self, instance):
        if instance.pipeline.stages.count() == 1:
            raise ValidationError("A pipeline must keep at least one stage.")
        instance.delete()
