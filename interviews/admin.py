from django.contrib import admin

from interviews.models import Interview


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ["title", "application", "interview_type", "scheduled_at", "status"]
    list_filter = ["status", "interview_type"]
    search_fields = ["title", "application__candidate__email", "application__job__title"]
    autocomplete_fields = ["application", "interviewers", "created_by", "updated_by"]
