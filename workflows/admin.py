from django.contrib import admin

from workflows.models import Pipeline, Stage


class StageInline(admin.TabularInline):
    model = Stage
    fields = ["name", "stage_type", "order"]
    extra = 0


@admin.register(Pipeline)
class PipelineAdmin(admin.ModelAdmin):
    list_display = ["name", "company", "is_default", "created_at"]
    list_filter = ["is_default"]
    search_fields = ["name", "company__company_name"]
    autocomplete_fields = ["company", "created_by", "updated_by"]
    inlines = [StageInline]
