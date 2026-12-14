from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import (
    GenericAPIView,
    ListCreateAPIView,
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from Authentication.models import User
from Authentication.serializers import (
    ChangePasswordSerializer,
    GoogleLoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserSerializer,
)
from common.permissions import is_admin
from notifications.services import queue_email


def visible_users(user):
    """Admins see every account; everyone else sees only their own."""
    queryset = User.objects.select_related("created_by", "updated_by").order_by("-created_at")
    return queryset if is_admin(user) else queryset.filter(pk=user.pk)


class UserListCreateAPIView(ListCreateAPIView):
    serializer_class = UserSerializer
    filterset_fields = ["user_type", "is_active", "country"]
    search_fields = ["email", "first_name", "last_name", "phone"]

    def get_permissions(self):
        # Sign-up is open; listing is not.
        return [AllowAny()] if self.request.method == "POST" else [IsAuthenticated()]

    def get_queryset(self):
        return visible_users(self.request.user)


class UserRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'alias'

    def get_queryset(self):
        return visible_users(self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class CurrentUserAPIView(RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class ChangePasswordAPIView(GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={204: None})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class GoogleLoginAPIView(GenericAPIView):
    """
    Exchange a Google ID token for this API's tokens, creating the account if needed.
    A `password` error means the email already has an account: ask for its password
    and send the request again with it.
    """

    serializer_class = GoogleLoginSerializer
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=GoogleLoginSerializer)
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PasswordResetRequestAPIView(GenericAPIView):
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [AllowAny]

    @extend_schema(responses={204: None})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(
            email__iexact=serializer.validated_data["email"], is_active=True
        ).first()
        if user:
            query = urlencode({
                "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": default_token_generator.make_token(user),
            })
            queue_email(
                user.email,
                "Reset your password",
                f"Open this link to choose a new password:\n\n"
                f"{settings.PASSWORD_RESET_URL}?{query}\n\n"
                f"If you did not ask for this, ignore this email.",
            )
        # Same answer either way, so the endpoint does not reveal who has an account.
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetConfirmAPIView(GenericAPIView):
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [AllowAny]

    @extend_schema(responses={204: None})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
