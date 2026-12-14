from django.db import transaction
from rest_framework import serializers

from common.serializers import CommonUserSerializer
from interviews.models import Interview
from jobs.access import ManagedApplicationField
from scorecards.models import Scorecard, ScorecardCriterion


class ScorecardCriterionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScorecardCriterion
        fields = ["name", "score", "comment"]


class ScorecardSerializer(serializers.ModelSerializer):
    application = ManagedApplicationField()
    # Scorecard.clean() checks that the interview is for this application.
    interview = serializers.SlugRelatedField(
        slug_field="alias", queryset=Interview.objects.all(), required=False, allow_null=True
    )
    reviewer = CommonUserSerializer(read_only=True)
    criteria = ScorecardCriterionSerializer(
        many=True, allow_empty=False, help_text="Scores from 1 to 5. An update replaces them all."
    )
    average_score = serializers.SerializerMethodField()

    class Meta:
        model = Scorecard
        fields = [
            "alias",
            "application",
            "interview",
            "reviewer",
            "recommendation",
            "comments",
            "criteria",
            "average_score",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["alias", "created_at", "updated_at"]
        validators = []

    def get_average_score(self, obj) -> float | None:
        scores = [criterion.score for criterion in obj.criteria.all()]
        return round(sum(scores) / len(scores), 2) if scores else None

    def validate_application(self, application):
        if self.instance and self.instance.application_id != application.pk:
            raise serializers.ValidationError("A scorecard cannot move to another application.")
        return application

    def validate_criteria(self, criteria):
        names = [criterion["name"] for criterion in criteria]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Criterion names must be unique.")
        return criteria

    @transaction.atomic
    def create(self, validated_data):
        criteria = validated_data.pop("criteria")
        scorecard = Scorecard.objects.create(**validated_data)
        self._save_criteria(scorecard, criteria)
        return scorecard

    @transaction.atomic
    def update(self, instance, validated_data):
        criteria = validated_data.pop("criteria", None)
        instance = super().update(instance, validated_data)
        if criteria is not None:
            instance.criteria.all().delete()
            self._save_criteria(instance, criteria)
            # Drop the prefetched rows, or the response would show the old scores.
            getattr(instance, "_prefetched_objects_cache", {}).pop("criteria", None)
        return instance

    def _save_criteria(self, scorecard, criteria):
        ScorecardCriterion.objects.bulk_create(
            ScorecardCriterion(scorecard=scorecard, **criterion) for criterion in criteria
        )
