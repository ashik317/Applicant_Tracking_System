from django.urls import path

from Authentication.views import (
    ChangePasswordAPIView,
    CurrentUserAPIView,
    GoogleLoginAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    UserListCreateAPIView,
    UserRetrieveUpdateDestroyAPIView
)

urlpatterns = [
    path('google-login/', GoogleLoginAPIView.as_view(), name='google-login'),
    path(
        'user/',
        UserListCreateAPIView.as_view(),
        name='Authentication-list-create'
    ),
    path('user/me/', CurrentUserAPIView.as_view(), name='current-user'),
    path('user/me/change-password/', ChangePasswordAPIView.as_view(), name='change-password'),
    path('password-reset/', PasswordResetRequestAPIView.as_view(), name='password-reset'),
    path(
        'password-reset/confirm/',
        PasswordResetConfirmAPIView.as_view(),
        name='password-reset-confirm'
    ),
    path(
        'user/<uuid:alias>/',
        UserRetrieveUpdateDestroyAPIView.as_view(),
        name='Authentication-retrieve-update-destroy'
    ),
]
