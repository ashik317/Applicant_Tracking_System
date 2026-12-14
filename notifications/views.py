import django_filters
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.generics import GenericAPIView, ListAPIView, RetrieveDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from notifications.models import Notification
from notifications.serializers import NotificationSerializer, UnreadCountSerializer


class NotificationFilter(django_filters.FilterSet):
    is_read = django_filters.BooleanFilter(
        field_name="read_at", lookup_expr="isnull", exclude=True
    )

    class Meta:
        model = Notification
        fields = ["notification_type"]


class NotificationViewMixin:
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer
    queryset = Notification.objects.select_related("application")

    def get_queryset(self):
        return super().get_queryset().filter(recipient_id=self.request.user.pk)


class NotificationListAPIView(NotificationViewMixin, ListAPIView):
    filterset_class = NotificationFilter


class NotificationRetrieveDestroyAPIView(NotificationViewMixin, RetrieveDestroyAPIView):
    lookup_field = "alias"


class NotificationReadAPIView(NotificationViewMixin, GenericAPIView):
    lookup_field = "alias"

    @extend_schema(request=None, responses=NotificationSerializer)
    def post(self, request, alias):
        notification = self.get_object()
        if notification.read_at is None:
            notification.read_at = timezone.now()
            notification.save()
        return Response(self.get_serializer(notification).data)


class NotificationReadAllAPIView(NotificationViewMixin, GenericAPIView):
    @extend_schema(request=None, responses=UnreadCountSerializer)
    def post(self, request):
        self.get_queryset().filter(read_at__isnull=True).update(read_at=timezone.now())
        return Response({"unread": 0})


class NotificationUnreadCountAPIView(NotificationViewMixin, GenericAPIView):
    @extend_schema(responses=UnreadCountSerializer)
    def get(self, request):
        return Response({"unread": self.get_queryset().filter(read_at__isnull=True).count()})
