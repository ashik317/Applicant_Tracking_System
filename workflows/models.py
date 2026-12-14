from django.db import models, transaction
from django.db.models import Q

from common.enums import StageTypeChoices
from common.models import CreatedAtUpdatedAtBaseModel
from companies.models import Company


class PipelineManager(models.Manager):
    @transaction.atomic
    def default_for(self, company, user=None):
        """The company's default pipeline, created with standard stages if missing."""
        # Lock the company so two requests cannot both create one.
        Company.objects.select_for_update().get(pk=company.pk)
        pipeline = self.filter(company=company, is_default=True).first()
        if pipeline is None:
            pipeline = self.create(
                company=company, name="Default", is_default=True, created_by=user
            )
            for order, stage_type in enumerate(StageTypeChoices, start=1):
                Stage.objects.create(
                    pipeline=pipeline,
                    name=str(stage_type.label),
                    stage_type=stage_type,
                    order=order,
                    created_by=user,
                )
        return pipeline


class Pipeline(CreatedAtUpdatedAtBaseModel):
    """The ordered stages an application moves through."""

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="pipelines")
    name = models.CharField(max_length=150)
    is_default = models.BooleanField(default=False)

    objects = PipelineManager()

    class Meta(CreatedAtUpdatedAtBaseModel.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["company"],
                condition=Q(is_default=True),
                name="one_default_pipeline_per_company",
            ),
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.is_default:
                Pipeline.objects.filter(company=self.company, is_default=True).exclude(
                    pk=self.pk
                ).update(is_default=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.company})"


class Stage(CreatedAtUpdatedAtBaseModel):
    pipeline = models.ForeignKey(Pipeline, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField(max_length=100)
    stage_type = models.CharField(
        max_length=20,
        choices=StageTypeChoices.choices,
        default=StageTypeChoices.SCREENING,
        help_text="Reaching a 'hired' stage marks the application as hired.",
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("order", "id")
        constraints = [
            models.UniqueConstraint(
                fields=["pipeline", "name"], name="unique_stage_name_per_pipeline"
            ),
        ]

    def __str__(self):
        return self.name
