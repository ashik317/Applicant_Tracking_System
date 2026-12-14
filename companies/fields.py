from rest_framework import serializers

from companies.models import Company


class ManagedCompanyField(serializers.SlugRelatedField):
    """A company by alias, limited to the ones the requesting user manages."""

    def __init__(self, **kwargs):
        super().__init__(slug_field="alias", queryset=Company.objects.all(), **kwargs)

    def get_queryset(self):
        request = self.context.get("request")
        return Company.objects.managed_by(getattr(request, "user", None))
