from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from common.permissions import IsRecruiterOrAdmin
from companies.models import Company
from jobs.access import managed_applications
from jobs.models import Application, Job
from reports import services
from reports.filters import ReportFilter
from reports.serializers import JobFunnelSerializer, OverviewSerializer


class ReportAPIView(GenericAPIView):
    """Reports cover only the companies the requesting user manages."""

    permission_classes = [IsRecruiterOrAdmin]
    queryset = Application.objects.all()
    pagination_class = None
    filterset_class = ReportFilter
    search_fields = []

    def get_queryset(self):
        return managed_applications(self.request.user)

    def get_jobs(self):
        return Job.objects.filter(company__in=Company.objects.managed_by(self.request.user))


class OverviewReportAPIView(ReportAPIView):
    serializer_class = OverviewSerializer

    @extend_schema(responses=OverviewSerializer)
    def get(self, request):
        applications = self.filter_queryset(self.get_queryset())
        # The filters were validated above; the dates apply to applications only.
        jobs = self.get_jobs()
        if company := request.query_params.get("company"):
            jobs = jobs.filter(company__alias=company)
        if job := request.query_params.get("job"):
            jobs = jobs.filter(alias=job)
        return Response(self.get_serializer(services.overview(applications, jobs)).data)


class JobFunnelReportAPIView(ReportAPIView):
    serializer_class = JobFunnelSerializer
    filterset_class = None
    filter_backends = []

    @extend_schema(responses=JobFunnelSerializer)
    def get(self, request, alias):
        job = get_object_or_404(self.get_jobs().select_related("pipeline"), alias=alias)
        return Response(self.get_serializer(services.job_funnel(job)).data)


class ApplicationExportAPIView(ReportAPIView):
    @extend_schema(responses={(200, "text/csv"): OpenApiTypes.STR})
    def get(self, request):
        applications = self.filter_queryset(self.get_queryset())
        # The BOM makes Excel read the file as UTF-8.
        return HttpResponse(
            "﻿" + services.applications_csv(applications),
            content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="applications.csv"'},
        )
