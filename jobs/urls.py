from django.urls import path

from jobs.views import (
    ApplicationEventListAPIView,
    ApplicationListCreateAPIView,
    ApplicationMoveAPIView,
    ApplicationRejectAPIView,
    ApplicationRetrieveAPIView,
    ApplicationWithdrawAPIView,
    JobListCreateAPIView,
    JobRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("job-list/", JobListCreateAPIView.as_view(), name="job-list-create"),
    path("job-list/<uuid:alias>/", JobRetrieveUpdateDestroyAPIView.as_view(), name="job-detail"),
    path("application-list/", ApplicationListCreateAPIView.as_view(), name="application-list-create"),
    path("application-list/<uuid:alias>/", ApplicationRetrieveAPIView.as_view(), name="application-detail"),
    path("application-list/<uuid:alias>/history/", ApplicationEventListAPIView.as_view(), name="application-history"),
    path("application-list/<uuid:alias>/move/", ApplicationMoveAPIView.as_view(), name="application-move"),
    path("application-list/<uuid:alias>/reject/", ApplicationRejectAPIView.as_view(), name="application-reject"),
    path("application-list/<uuid:alias>/withdraw/", ApplicationWithdrawAPIView.as_view(), name="application-withdraw"),
]
