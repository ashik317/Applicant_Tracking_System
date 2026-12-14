import django_filters

from jobs.models import Application


class ReportFilter(django_filters.FilterSet):
    """`date_from` and `date_to` are the dates of application, both inclusive."""

    company = django_filters.UUIDFilter(field_name="job__company__alias")
    job = django_filters.UUIDFilter(field_name="job__alias")
    date_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    date_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Application
        fields = []
