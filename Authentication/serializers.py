from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.tokens import RefreshToken

from common.enums import UserRoleChoices
from common.permissions import is_admin
from common.serializers import CommonUserSerializer
from Authentication.google import verify_google_token
from Authentication.models import User

class UserSerializer(serializers.ModelSerializer):
    alias = serializers.UUIDField(read_only=True)
    password = serializers.CharField(write_only=True, required=False)
    created_by = CommonUserSerializer(read_only=True)
    updated_by = CommonUserSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'alias',
            'email',
            'password',
            'phone',
            'title',
            'first_name',
            'middle_name',
            'last_name',
            'profile_image',
            'nid',
            'user_type',
            'city',
            'state',
            'country',
            'zip_code',
            'address',
            'created_by',
            'updated_by',
            'updated_at',
            'created_at',
        ]
        read_only_fields = [
            'alias',
            'created_at',
            'created_by',
            'updated_at',
            'updated_by'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        req = self.context.get('request')
        if req:
            if req.method in("PUT", "PATCH"):
                self.fields.pop('email', None)
                self.fields.pop('password', None)

            elif req.method == "POST":
                self.fields["password"].required = True

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_user_type(self, value):
        request = self.context.get("request")
        if is_admin(getattr(request, "user", None)):
            return value
        # People may sign up as a candidate or recruiter, but not change role later.
        if self.instance is not None and value != self.instance.user_type:
            raise serializers.ValidationError("Only an admin can change the user type.")
        if self.instance is None and value == UserRoleChoices.ADMIN:
            raise serializers.ValidationError("Only an admin can create an admin.")
        return value

    def create(self, validated_data):
        request = self.context.get("request")
        password = validated_data.pop("password")

        validated_data.pop("created_by", None)
        validated_data.pop("updated_by", None)

        user = User(**validated_data)
        user.set_password(password)

        if getattr(request, "user", None) and request.user.is_authenticated:
            user.created_by = request.user

        user.updated_by = None

        user.save()
        return user

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if getattr(instance, "updated_by_id", None) is None:
            data["updated_by"] = None
        return data


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField(write_only=True)
    token = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            pk = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=pk, is_active=True)
        except (User.DoesNotExist, ValueError, OverflowError):
            user = None
        if user is None or not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError("The reset link is invalid or has expired.")
        try:
            validate_password(attrs["new_password"], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages})
        attrs["user"] = user
        return attrs

    def save(self, **kwargs):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField(
        write_only=True, help_text="The `credential` returned by Google Sign-In."
    )
    user_type = serializers.ChoiceField(
        choices=[
            (role.value, role.label)
            for role in (UserRoleChoices.CANDIDATE, UserRoleChoices.RECRUITER)
        ],
        default=UserRoleChoices.CANDIDATE,
        write_only=True,
        help_text="Used only when this creates a new account.",
    )
    password = serializers.CharField(
        write_only=True,
        required=False,
        trim_whitespace=False,
        help_text="Needed once, to connect Google to an account that already has this email.",
    )
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)
    created = serializers.BooleanField(read_only=True)

    def create(self, validated_data):
        claims = verify_google_token(validated_data["id_token"])
        user = User.objects.filter(google_id=claims["sub"]).first()
        created = False
        if user is None:
            user = User.objects.filter(email__iexact=claims["email"]).first()
            if user is None:
                user = self._sign_up(claims, validated_data["user_type"])
                created = True
            else:
                self._connect(user, claims, validated_data.get("password"))
        if not user.is_active:
            raise PermissionDenied("This account is disabled.")
        refresh = RefreshToken.for_user(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "created": created,
        }

    def _sign_up(self, claims, user_type):
        user = User(
            email=User.objects.normalize_email(claims["email"]),
            first_name=(claims.get("given_name") or "")[:50],
            last_name=(claims.get("family_name") or "")[:50],
            user_type=user_type,
            google_id=claims["sub"],
        )
        user.set_unusable_password()
        user.save()
        return user

    def _connect(self, user, claims, password):
        # Sign-up does not verify emails, so someone else may have registered this
        # address first. Connecting silently would leave them a way into the account.
        if user.google_id:
            raise serializers.ValidationError(
                {"id_token": "This email is connected to another Google account."}
            )
        if not password:
            raise serializers.ValidationError({
                "password": "An account with this email already exists. "
                            "Enter its password to connect Google."
            })
        if not user.check_password(password):
            raise serializers.ValidationError({"password": "The password is incorrect."})
        user.google_id = claims["sub"]
        user.save()
