from django.urls import path

from reports.views import (
    ApplicationExportAPIView,
    JobFunnelReportAPIView,
    OverviewReportAPIView,
)

urlpatterns = [
    path("report/overview/", OverviewReportAPIView.as_view(), name="report-overview"),
    path("report/job/<uuid:alias>/funnel/", JobFunnelReportAPIView.as_view(), name="report-job-funnel"),
    path("report/applications.csv", ApplicationExportAPIView.as_view(), name="report-applications-csv"),
]
