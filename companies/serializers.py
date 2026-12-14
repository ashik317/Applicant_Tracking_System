from django.contrib.auth import get_user_model
from rest_framework import serializers
from common.enums import BenefitsOfferedChoices, UserRoleChoices
from common.serializers import CommonUserSerializer
from companies.fields import ManagedCompanyField
from companies.models import Company, Department, CompanyLocation, CompanyDocument


class DepartmentSerializer(serializers.ModelSerializer):
    company = ManagedCompanyField()

    class Meta:
        model = Department
        fields = [
            "id",
            "company",
            "name",
            "description",
        ]

class CompanyLocationSerializer(serializers.ModelSerializer):
    company = ManagedCompanyField()

    class Meta:
        model = CompanyLocation
        fields = [
            "id",
            "company",
            "city",
            "state",
            "country",
            "postal_code",
        ]

class CompanyDocumentSerializer(serializers.ModelSerializer):
    company = ManagedCompanyField()
    created_by = CommonUserSerializer(read_only=True)
    updated_by = CommonUserSerializer(read_only=True)
    class Meta:
        model = CompanyDocument
        fields = [
            "alias",
            "company",
            "document_type",
            "document",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]
        read_only_fields = [
            "alias",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by"
        ]

class CompanySerializer(serializers.ModelSerializer):
    benefits_offered = serializers.ListField(
        child=serializers.ChoiceField(choices=BenefitsOfferedChoices.choices),
        required=False,
        allow_empty=True,
        default=list,
    )
    created_by = CommonUserSerializer(read_only=True)
    updated_by = CommonUserSerializer(read_only=True)
    class Meta:
        model = Company
        fields = [
            "alias",
            "company_name",
            "industry",
            "company_size",
            "description",
            "website_url",
            "location",
            "contact_email",
            "contact_phone",
            "hiring_status",
            "remote_option",
            "benefits_offered",
            "logo",
            "linkedin_url",
            "twitter_url",
            "facebook_url",
            "instagram_url",
            "youtube_url",
            "tax_id",
            "registration_number",
            "legal_status",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]
        read_only_fields = [
            "alias",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]


class CompanyMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        user = get_user_model().objects.filter(
            email__iexact=value, user_type=UserRoleChoices.RECRUITER, is_active=True
        ).first()
        if user is None:
            raise serializers.ValidationError("No active recruiter has this email.")
        self.user = user
        return value
