from django.conf import settings
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError


class GoogleLoginUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Google login is not available."
    default_code = "google_login_unavailable"


def verify_google_token(token):
    """Return the claims of a Google ID token issued for this app."""
    if not settings.GOOGLE_CLIENT_IDS:
        raise GoogleLoginUnavailable()
    try:
        # Checks the signature, expiry, issuer and audience.
        claims = id_token.verify_oauth2_token(
            token, Request(), settings.GOOGLE_CLIENT_IDS, clock_skew_in_seconds=10
        )
    except TransportError as exc:
        raise GoogleLoginUnavailable("Google could not be reached. Try again.") from exc
    except (ValueError, GoogleAuthError) as exc:
        raise ValidationError({"id_token": "Invalid or expired Google token."}) from exc
    if not claims.get("email") or claims.get("email_verified") is not True:
        raise ValidationError({"id_token": "The Google account has no verified email."})
    return claims
