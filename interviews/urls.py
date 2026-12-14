from django.urls import path

from interviews.views import (
    InterviewListCreateAPIView,
    InterviewRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("interview-list/", InterviewListCreateAPIView.as_view(), name="interview-list-create"),
    path("interview-list/<uuid:alias>/", InterviewRetrieveUpdateDestroyAPIView.as_view(), name="interview-detail"),
]
