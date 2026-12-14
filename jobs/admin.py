from django.contrib import admin

from jobs.models import Application, ApplicationEvent, Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["title", "company", "status", "employment_type", "deadline", "created_at"]
    list_filter = ["status", "employment_type", "experience_level", "remote_option"]
    search_fields = ["title", "company__company_name"]
    autocomplete_fields = ["company", "pipeline", "created_by", "updated_by"]
    raw_id_fields = ["department"]


class ApplicationEventInline(admin.TabularInline):
    model = ApplicationEvent
    fields = ["from_stage", "to_stage", "status", "note", "created_by", "created_at"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Stage and status are read-only: the API records history and notifies people."""

    list_display = ["candidate", "job", "stage", "status", "source", "created_at"]
    list_filter = ["status", "source"]
    search_fields = ["candidate__email", "job__title"]
    readonly_fields = ["job", "candidate", "resume", "stage", "status", "closed_at"]
    autocomplete_fields = ["created_by", "updated_by"]
    inlines = [ApplicationEventInline]

    def has_add_permission(self, request):
        return False
