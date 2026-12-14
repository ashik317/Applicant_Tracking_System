from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from common.enums import FileTypeChoices
from common.models import CreatedAtUpdatedAtBaseModel

DOCUMENT_EXTENSIONS = {".pdf", ".doc", ".docx"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
MAX_FILE_SIZE = 5 * 1024 * 1024


def private_storage():
    return storages["private"]


def upload_path(instance, filename):
    # Stored under a random name; the original one is kept in `original_name`.
    return f"candidate_files/{instance.alias}{Path(filename).suffix.lower()}"


class CandidateFile(CreatedAtUpdatedAtBaseModel):
    """A private upload, such as a resume. Read it through the download endpoint."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="files"
    )
    file_type = models.CharField(
        max_length=20, choices=FileTypeChoices.choices, default=FileTypeChoices.RESUME
    )
    file = models.FileField(upload_to=upload_path, storage=private_storage)
    original_name = models.CharField(max_length=255, editable=False)
    size = models.PositiveIntegerField(editable=False)

    def clean(self):
        if not self.file or self.file._committed:
            return
        allowed = set(DOCUMENT_EXTENSIONS)
        if self.file_type not in (FileTypeChoices.RESUME, FileTypeChoices.COVER_LETTER):
            allowed |= IMAGE_EXTENSIONS
        if Path(self.file.name).suffix.lower() not in allowed:
            raise ValidationError(
                {"file": f"Allowed file types: {', '.join(sorted(allowed))}."}
            )
        if self.file.size > MAX_FILE_SIZE:
            raise ValidationError({"file": "The file must be 5 MB or smaller."})

    def save(self, *args, **kwargs):
        if self.file and not self.file._committed:
            self.original_name = Path(self.file.name).name[-255:]
            self.size = self.file.size
        super().save(*args, **kwargs)

    def __str__(self):
        return self.original_name


@receiver(post_delete, sender=CandidateFile)
def delete_stored_file(sender, instance, **kwargs):
    if instance.file:
        storage, name = instance.file.storage, instance.file.name
        transaction.on_commit(lambda: storage.delete(name))
