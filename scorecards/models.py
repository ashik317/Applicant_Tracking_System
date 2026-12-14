from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from common.enums import RecommendationChoices
from common.models import CreatedAtUpdatedAtBaseModel
from interviews.models import Interview
from jobs.models import Application


class Scorecard(CreatedAtUpdatedAtBaseModel):
    """One reviewer's evaluation of an application, optionally for one interview."""

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="scorecards"
    )
    interview = models.ForeignKey(
        Interview, on_delete=models.SET_NULL, null=True, blank=True, related_name="scorecards"
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="scorecards"
    )
    recommendation = models.CharField(max_length=20, choices=RecommendationChoices.choices)
    comments = models.TextField(blank=True)

    class Meta(CreatedAtUpdatedAtBaseModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["interview", "reviewer"],
                condition=Q(interview__isnull=False),
                name="one_scorecard_per_interview_reviewer",
                violation_error_message="You have already scored this interview.",
            ),
        ]

    def clean(self):
        if self.interview_id and self.interview.application_id != self.application_id:
            raise ValidationError({"interview": "The interview is for another application."})

    def __str__(self):
        return f"{self.application}: {self.get_recommendation_display()}"


class ScorecardCriterion(models.Model):
    scorecard = models.ForeignKey(Scorecard, on_delete=models.CASCADE, related_name="criteria")
    name = models.CharField(max_length=100)
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ("id",)
        verbose_name_plural = "scorecard criteria"
        constraints = [
            models.UniqueConstraint(
                fields=["scorecard", "name"], name="unique_criterion_per_scorecard"
            ),
        ]

    def __str__(self):
        return f"{self.name}: {self.score}"
