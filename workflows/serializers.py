from django.db.models import Max
from rest_framework import serializers

from companies.fields import ManagedCompanyField
from companies.models import Company
from workflows.models import Pipeline, Stage


class PipelineStageSerializer(serializers.ModelSerializer):
    """A stage as nested inside its pipeline."""

    class Meta:
        model = Stage
        fields = ["alias", "name", "stage_type", "order"]
        read_only_fields = ["alias", "order"]


class PipelineSerializer(serializers.ModelSerializer):
    company = ManagedCompanyField()
    stages = PipelineStageSerializer(
        many=True,
        allow_empty=False,
        help_text="In order. After creation, change stages through /stage-list/.",
    )

    class Meta:
        model = Pipeline
        fields = ["alias", "company", "name", "is_default", "stages", "created_at", "updated_at"]
        read_only_fields = ["alias", "created_at", "updated_at"]
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if isinstance(self.instance, Pipeline):
            self.fields["stages"].read_only = True
            self.fields["company"].read_only = True

    def validate_stages(self, stages):
        names = [stage["name"] for stage in stages]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Stage names must be unique.")
        return stages

    def create(self, validated_data):
        stages = validated_data.pop("stages")
        pipeline = Pipeline.objects.create(**validated_data)
        for order, stage in enumerate(stages, start=1):
            Stage.objects.create(
                pipeline=pipeline, order=order, created_by=pipeline.created_by, **stage
            )
        return pipeline


class ManagedPipelineField(serializers.SlugRelatedField):
    def __init__(self, **kwargs):
        super().__init__(slug_field="alias", queryset=Pipeline.objects.all(), **kwargs)

    def get_queryset(self):
        request = self.context.get("request")
        companies = Company.objects.managed_by(getattr(request, "user", None))
        return Pipeline.objects.filter(company__in=companies)


class StageSerializer(serializers.ModelSerializer):
    pipeline = ManagedPipelineField()
    order = serializers.IntegerField(
        min_value=0, required=False, help_text="Defaults to the end of the pipeline."
    )

    class Meta:
        model = Stage
        fields = ["alias", "pipeline", "name", "stage_type", "order", "created_at", "updated_at"]
        read_only_fields = ["alias", "created_at", "updated_at"]
        validators = []

    def validate_pipeline(self, pipeline):
        if self.instance and self.instance.pipeline_id != pipeline.pk:
            raise serializers.ValidationError("A stage cannot move to another pipeline.")
        return pipeline

    def create(self, validated_data):
        if "order" not in validated_data:
            last = validated_data["pipeline"].stages.aggregate(last=Max("order"))["last"]
            validated_data["order"] = (last or 0) + 1
        return super().create(validated_data)
