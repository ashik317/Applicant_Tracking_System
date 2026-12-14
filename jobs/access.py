from django.db.models import Q
from rest_framework import serializers

from companies.models import Company
from jobs.models import Application


def managed_applications(user):
    """Applications to jobs at companies this user manages."""
    return Application.objects.filter(job__company__in=Company.objects.managed_by(user))


def visible_applications(user):
    """The user's own applications, plus the ones they manage."""
    return Application.objects.filter(
        Q(candidate_id=user.pk) | Q(job__company__in=Company.objects.managed_by(user))
    )


class ManagedApplicationField(serializers.SlugRelatedField):
    def __init__(self, **kwargs):
        super().__init__(slug_field="alias", queryset=Application.objects.all(), **kwargs)

    def get_queryset(self):
        request = self.context.get("request")
        return managed_applications(getattr(request, "user", None)).select_related(
            "job__company", "candidate"
        )
