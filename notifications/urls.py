from django.urls import path

from notifications.views import (
    NotificationListAPIView,
    NotificationReadAllAPIView,
    NotificationReadAPIView,
    NotificationRetrieveDestroyAPIView,
    NotificationUnreadCountAPIView,
)

urlpatterns = [
    path("notification-list/", NotificationListAPIView.as_view(), name="notification-list"),
    path("notification-list/read-all/", NotificationReadAllAPIView.as_view(), name="notification-read-all"),
    path("notification-list/unread-count/", NotificationUnreadCountAPIView.as_view(), name="notification-unread-count"),
    path("notification-list/<uuid:alias>/", NotificationRetrieveDestroyAPIView.as_view(), name="notification-detail"),
    path("notification-list/<uuid:alias>/read/", NotificationReadAPIView.as_view(), name="notification-read"),
]
