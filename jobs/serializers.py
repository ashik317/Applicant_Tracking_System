from rest_framework import serializers

from common.enums import FileTypeChoices
from common.serializers import CommonUserSerializer
from companies.fields import ManagedCompanyField
from companies.models import Company, Department
from files.models import CandidateFile
from files.serializers import CandidateFileSerializer
from jobs.models import Application, ApplicationEvent, Job
from workflows.models import Pipeline, Stage
from workflows.serializers import ManagedPipelineField, PipelineStageSerializer


class ManagedDepartmentField(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        request = self.context.get("request")
        companies = Company.objects.managed_by(getattr(request, "user", None))
        return Department.objects.filter(company__in=companies)


class JobSerializer(serializers.ModelSerializer):
    company = ManagedCompanyField()
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    department = ManagedDepartmentField(
        queryset=Department.objects.all(), required=False, allow_null=True
    )
    pipeline = ManagedPipelineField(
        required=False, help_text="Defaults to the company's default pipeline."
    )
    is_accepting = serializers.BooleanField(read_only=True)

    class Meta:
        model = Job
        fields = [
            "alias",
            "company",
            "company_name",
            "department",
            "pipeline",
            "title",
            "description",
            "requirements",
            "skills",
            "location",
            "employment_type",
            "experience_level",
            "remote_option",
            "salary_min",
            "salary_max",
            "currency",
            "vacancies",
            "status",
            "deadline",
            "is_accepting",
            "published_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["alias", "published_at", "created_at", "updated_at"]

    def validate(self, attrs):
        if self.instance:
            if attrs.get("company", self.instance.company) != self.instance.company:
                raise serializers.ValidationError(
                    {"company": "A job cannot move to another company."}
                )
            pipeline = attrs.get("pipeline", self.instance.pipeline)
            if pipeline != self.instance.pipeline and self.instance.applications.exists():
                raise serializers.ValidationError(
                    {"pipeline": "The pipeline cannot change once the job has applications."}
                )
        return attrs

    def create(self, validated_data):
        if "pipeline" not in validated_data:
            validated_data["pipeline"] = Pipeline.objects.default_for(
                validated_data["company"], validated_data.get("created_by")
            )
        return super().create(validated_data)


class OwnResumeField(serializers.SlugRelatedField):
    def get_queryset(self):
        user = getattr(self.context.get("request"), "user", None)
        return CandidateFile.objects.filter(
            owner_id=getattr(user, "pk", None), file_type=FileTypeChoices.RESUME
        )


class OpenJobField(serializers.SlugRelatedField):
    # Evaluated per request: the deadline check depends on today's date.
    def get_queryset(self):
        return Job.objects.accepting().select_related("company", "pipeline")


class ApplicationSerializer(serializers.ModelSerializer):
    job = OpenJobField(slug_field="alias", queryset=Job.objects.all())
    job_title = serializers.CharField(source="job.title", read_only=True)
    company_name = serializers.CharField(source="job.company.company_name", read_only=True)
    candidate = CommonUserSerializer(read_only=True)
    resume = OwnResumeField(
        slug_field="alias",
        queryset=CandidateFile.objects.all(),
        write_only=True,
        help_text="Alias of one of your uploaded files of type 'resume'.",
    )
    resume_file = CandidateFileSerializer(source="resume", read_only=True)
    stage = PipelineStageSerializer(read_only=True)

    class Meta:
        model = Application
        fields = [
            "alias",
            "job",
            "job_title",
            "company_name",
            "candidate",
            "resume",
            "resume_file",
            "cover_letter",
            "source",
            "stage",
            "status",
            "closed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["alias", "status", "closed_at", "created_at", "updated_at"]


class ApplicationEventSerializer(serializers.ModelSerializer):
    from_stage = serializers.CharField(source="from_stage.name", default=None, read_only=True)
    to_stage = serializers.CharField(source="to_stage.name", read_only=True)
    created_by = CommonUserSerializer(read_only=True)

    class Meta:
        model = ApplicationEvent
        fields = ["alias", "from_stage", "to_stage", "status", "note", "created_by", "created_at"]
        read_only_fields = fields


class NoteSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        help_text="Internal; not shown to the candidate.",
    )


class MoveApplicationSerializer(NoteSerializer):
    stage = serializers.SlugRelatedField(slug_field="alias", queryset=Stage.objects.all())
