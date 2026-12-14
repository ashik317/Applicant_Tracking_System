from rest_framework import serializers

from files.models import CandidateFile


class CandidateFileSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    download_url = serializers.HyperlinkedIdentityField(
        view_name="file-download", lookup_field="alias"
    )

    class Meta:
        model = CandidateFile
        fields = [
            "alias",
            "file_type",
            "file",
            "original_name",
            "size",
            "download_url",
            "created_at",
        ]
        read_only_fields = ["alias", "original_name", "size", "created_at"]
