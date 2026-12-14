from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    GenericAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.permissions import IsRecruiterOrAdmin, ManagesCompanyOrReadOnly, is_recruiter
from common.serializers import CommonUserSerializer
from common.views import AuditMixin
from companies.models import Company, CompanyDocument, CompanyLocation, Department
from companies.serializers import (
    CompanySerializer,
    CompanyDocumentSerializer,
    CompanyLocationSerializer,
    CompanyMemberSerializer,
    DepartmentSerializer,
)


#Create Company List Create api.
class CompanyListCreateAPIView(AuditMixin, ListCreateAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanySerializer
    queryset = Company.objects.select_related("created_by", "updated_by")
    filterset_fields = [
        "company_name",
        "contact_email",
        "contact_phone",
        "industry",
        "company_size",
        "hiring_status",
        "remote_option",
    ]
    search_fields = [
        "company_name",
        "contact_email",
        "contact_phone",
        "location",
    ]
    ordering_fields = [
        "company_name",
        "contact_email",
        "contact_phone",
        "created_at",
    ]
    ordering = ["company_name"]

    def perform_create(self, serializer):
        super().perform_create(serializer)
        if is_recruiter(self.request.user):
            serializer.instance.members.add(self.request.user)

# Company Update Delete api.
class CompanyRetrieveUpdateDestroyAPIView(AuditMixin, RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanySerializer
    queryset = Company.objects.select_related("created_by", "updated_by")
    lookup_field = 'alias'
    company_attr = None


class CompanyMembersMixin:
    permission_classes = [IsRecruiterOrAdmin]
    serializer_class = CompanyMemberSerializer

    def get_company(self):
        return get_object_or_404(
            Company.objects.managed_by(self.request.user), alias=self.kwargs["alias"]
        )


# Recruiters who manage a company.
class CompanyMemberListCreateAPIView(CompanyMembersMixin, GenericAPIView):
    pagination_class = None
    filter_backends = []

    @extend_schema(responses=CommonUserSerializer(many=True))
    def get(self, request, alias):
        members = self.get_company().members.order_by("email")
        return Response(CommonUserSerializer(members, many=True).data)

    @extend_schema(responses={201: CommonUserSerializer})
    def post(self, request, alias):
        company = self.get_company()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company.members.add(serializer.user)
        return Response(
            CommonUserSerializer(serializer.user).data, status=status.HTTP_201_CREATED
        )


class CompanyMemberDestroyAPIView(CompanyMembersMixin, GenericAPIView):
    @extend_schema(request=None, responses={204: None})
    def delete(self, request, alias, user_alias):
        company = self.get_company()
        member = get_object_or_404(company.members, alias=user_alias)
        if company.members.count() == 1:
            raise ValidationError("A company must keep at least one member.")
        company.members.remove(member)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DepartmentListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.select_related("company").order_by("name", "id")
    filterset_fields = ["company__alias"]
    search_fields = ["name"]


class DepartmentRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.select_related("company")


class LocationListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanyLocationSerializer
    queryset = CompanyLocation.objects.select_related("company").order_by("country", "city", "id")
    filterset_fields = ["company__alias", "country", "city"]
    search_fields = ["city", "state", "country"]


class LocationRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanyLocationSerializer
    queryset = CompanyLocation.objects.select_related("company")


# Document List Create views.
class DocumentListCreateAPIView(AuditMixin, ListCreateAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanyDocumentSerializer
    queryset = CompanyDocument.objects.select_related("company", "created_by", "updated_by")
    filterset_fields = ["company__alias", "document_type"]

# Document Retrieve Update Delete api.
class DocumentRetrieveUpdateDestroyAPIView(AuditMixin, RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, ManagesCompanyOrReadOnly]
    serializer_class = CompanyDocumentSerializer
    lookup_field = 'alias'
    queryset = CompanyDocument.objects.select_related("company", "created_by", "updated_by")
