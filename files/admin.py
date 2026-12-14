from django.contrib import admin

from files.models import CandidateFile


@admin.register(CandidateFile)
class CandidateFileAdmin(admin.ModelAdmin):
    list_display = ["original_name", "owner", "file_type", "size", "created_at"]
    list_filter = ["file_type"]
    search_fields = ["original_name", "owner__email"]
    # Private files have no URL, so the admin cannot link to them.
    exclude = ["file"]
    readonly_fields = ["original_name", "size"]
    autocomplete_fields = ["owner", "created_by", "updated_by"]

    def has_add_permission(self, request):
        return False
