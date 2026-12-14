import django_filters
from django.db.models.functions import Coalesce

from jobs.models import Job


class JobFilter(django_filters.FilterSet):
    company = django_filters.UUIDFilter(field_name="company__alias")
    location = django_filters.CharFilter(lookup_expr="icontains")
    # Searches the array as text, so "python" finds "Python".
    skill = django_filters.CharFilter(field_name="skills", lookup_expr="icontains")
    # Compared with the top of the range, or the bottom when no top is given.
    salary_at_least = django_filters.NumberFilter(method="filter_salary")

    class Meta:
        model = Job
        fields = ["status", "employment_type", "experience_level", "remote_option", "department"]

    def filter_salary(self, queryset, name, value):
        return queryset.alias(pay=Coalesce("salary_max", "salary_min")).filter(pay__gte=value)
