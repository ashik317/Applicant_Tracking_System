from django.urls import path

from workflows.views import (
    PipelineListCreateAPIView,
    PipelineRetrieveUpdateDestroyAPIView,
    StageListCreateAPIView,
    StageRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("pipeline-list/", PipelineListCreateAPIView.as_view(), name="pipeline-list-create"),
    path("pipeline-list/<uuid:alias>/", PipelineRetrieveUpdateDestroyAPIView.as_view(), name="pipeline-detail"),
    path("stage-list/", StageListCreateAPIView.as_view(), name="stage-list-create"),
    path("stage-list/<uuid:alias>/", StageRetrieveUpdateDestroyAPIView.as_view(), name="stage-detail"),
]
