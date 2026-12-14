from django.contrib import admin

from scorecards.models import Scorecard, ScorecardCriterion


class ScorecardCriterionInline(admin.TabularInline):
    model = ScorecardCriterion
    extra = 0


@admin.register(Scorecard)
class ScorecardAdmin(admin.ModelAdmin):
    list_display = ["application", "reviewer", "recommendation", "created_at"]
    list_filter = ["recommendation"]
    search_fields = ["application__candidate__email", "application__job__title"]
    autocomplete_fields = ["application", "interview", "reviewer", "created_by", "updated_by"]
    inlines = [ScorecardCriterionInline]
