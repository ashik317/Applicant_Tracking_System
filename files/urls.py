from django.urls import path

from files.views import (
    FileDownloadAPIView,
    FileListCreateAPIView,
    FileRetrieveDestroyAPIView,
)

urlpatterns = [
    path("file-list/", FileListCreateAPIView.as_view(), name="file-list-create"),
    path("file-list/<uuid:alias>/", FileRetrieveDestroyAPIView.as_view(), name="file-detail"),
    path("file-list/<uuid:alias>/download/", FileDownloadAPIView.as_view(), name="file-download"),
]
