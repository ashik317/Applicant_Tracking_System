from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.generics import ListCreateAPIView, RetrieveDestroyAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from companies.models import Company
from files.models import CandidateFile
from files.serializers import CandidateFileSerializer


class FileListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CandidateFileSerializer
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ["file_type"]
    search_fields = ["original_name"]

    def get_queryset(self):
        return CandidateFile.objects.filter(owner_id=self.request.user.pk)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user, created_by=self.request.user)


class FileRetrieveDestroyAPIView(RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CandidateFileSerializer
    lookup_field = "alias"

    def get_queryset(self):
        return CandidateFile.objects.filter(owner_id=self.request.user.pk)


class FileDownloadAPIView(APIView):
    """The owner, and anyone managing a company the file was sent to, may download it."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    def get(self, request, alias):
        companies = Company.objects.managed_by(request.user)
        files = CandidateFile.objects.filter(
            Q(owner=request.user) | Q(applications__job__company__in=companies)
        ).distinct()
        file = get_object_or_404(files, alias=alias)
        return FileResponse(
            file.file.open("rb"), as_attachment=True, filename=file.original_name
        )
