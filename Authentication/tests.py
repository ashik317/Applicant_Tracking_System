import re
from unittest import mock

from django.test import override_settings
from django.urls import reverse
from google.auth.exceptions import TransportError

from Authentication.models import User
from common.testing import PASSWORD, ATSTestCase


class UserTests(ATSTestCase):
    def sign_up(self, expect=201, **kwargs):
        data = {"email": "new@x.com", "password": PASSWORD, **kwargs}
        return self.call("post", "/user/", data, expect)

    def get_tokens(self, password=PASSWORD, expect=200):
        return self.call(
            "post", "/token/", {"email": "cand@x.com", "password": password}, expect
        )

    def test_sign_up_as_candidate_or_recruiter(self):
        self.assertEqual(self.sign_up()["user_type"], "CANDIDATE")
        self.sign_up(email="r@new.com", user_type="RECRUITER")

    def test_sign_up_cannot_create_an_admin(self):
        self.sign_up(400, user_type="ADMIN")
        self.login(self.admin)
        self.sign_up(user_type="ADMIN")

    def test_weak_password_is_refused(self):
        self.assertIn("password", self.sign_up(400, password="12345"))

    def test_user_list(self):
        self.call("get", "/user/", expect=401)
        self.login(self.candidate)
        self.assertEqual(self.call("get", "/user/")["count"], 1)
        self.login(self.admin)
        self.assertEqual(self.call("get", "/user/")["count"], 5)

    def test_cannot_touch_another_user(self):
        self.login(self.recruiter)
        url = f"/user/{self.candidate.alias}/"
        self.call("get", url, expect=404)
        self.call("patch", url, {"city": "Dhaka"}, 404)
        self.call("delete", url, expect=404)

    def test_only_an_admin_changes_the_role(self):
        self.login(self.candidate)
        self.call("patch", "/user/me/", {"user_type": "ADMIN"}, 400)
        self.assertEqual(self.call("patch", "/user/me/", {"city": "Dhaka"})["city"], "Dhaka")
        self.login(self.admin)
        self.call("patch", f"/user/{self.candidate.alias}/", {"user_type": "RECRUITER"})

    def test_password_change_revokes_tokens(self):
        access = self.get_tokens()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        self.call("get", "/user/me/")
        url = "/user/me/change-password/"
        self.call("post", url, {"current_password": "no", "new_password": "N3w-pass-word"}, 400)
        self.call("post", url, {"current_password": PASSWORD, "new_password": "N3w-pass-word"}, 204)
        self.call("get", "/user/me/", expect=401)
        self.client.credentials()
        self.get_tokens(expect=401)
        self.get_tokens("N3w-pass-word")

    def test_logout_blacklists_the_refresh_token(self):
        refresh = self.get_tokens()["refresh"]
        self.call("post", "/token/blacklist/", {"refresh": refresh})
        self.call("post", "/token/refresh/", {"refresh": refresh}, 401)

    def test_password_reset(self):
        with mock.patch("notifications.services.send_email.delay") as delay:
            with self.captureOnCommitCallbacks(execute=True):
                self.call("post", "/password-reset/", {"email": "nobody@x.com"}, 204)
                self.call("post", "/password-reset/", {"email": "cand@x.com"}, 204)
        delay.assert_called_once()
        uid, token = re.search(r"uid=([^&]+)&token=(\S+)", delay.call_args[0][2]).groups()
        data = {"uid": uid, "token": token, "new_password": "N3w-pass-word"}
        url = "/password-reset/confirm/"
        self.call("post", url, {**data, "token": "bad"}, 400)
        self.call("post", url, {**data, "uid": "!!"}, 400)
        self.call("post", url, {**data, "new_password": "123"}, 400)
        self.call("post", url, data, 204)
        self.call("post", url, data, 400)
        self.get_tokens("N3w-pass-word")

    def test_admin_site_hashes_passwords(self):
        root = User.objects.create_superuser("root@x.com", PASSWORD, first_name="R", last_name="T")
        self.assertEqual(root.user_type, "ADMIN")
        self.client.force_login(root)
        response = self.client.post(reverse("admin:Authentication_user_add"), {
            "email": "made@x.com", "first_name": "A", "last_name": "B",
            "user_type": "RECRUITER", "usable_password": "true",
            "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.get(email="made@x.com").check_password(PASSWORD))


@override_settings(GOOGLE_CLIENT_IDS=["client-1"])
class GoogleLoginTests(ATSTestCase):
    def google(self, expect=200, claims=None, error=None, **data):
        claims = {
            "sub": "g-1", "email": "new@gmail.com", "email_verified": True,
            "given_name": "Ana", "family_name": "Khan", **(claims or {}),
        }
        with mock.patch(
            "Authentication.google.id_token.verify_oauth2_token",
            return_value=claims, side_effect=error,
        ) as verify:
            body = self.call("post", "/google-login/", {"id_token": "t", **data}, expect)
        if verify.called:
            self.assertEqual(verify.call_args[0][2], ["client-1"])
        return body

    def test_first_login_creates_an_account_and_later_ones_reuse_it(self):
        body = self.google(user_type="RECRUITER")
        self.assertTrue(body["created"])
        user = User.objects.get(email="new@gmail.com")
        self.assertEqual((user.first_name, user.user_type), ("Ana", "RECRUITER"))
        self.assertFalse(user.has_usable_password())
        # Found by Google ID, even after the Google email changes.
        self.assertFalse(self.google(claims={"email": "changed@gmail.com"})["created"])
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
        self.assertEqual(self.call("get", "/user/me/")["email"], "new@gmail.com")
        self.call("post", "/token/refresh/", {"refresh": body["refresh"]})

    def test_cannot_sign_up_as_admin(self):
        self.google(400, user_type="ADMIN")

    def test_existing_account_needs_its_password_once(self):
        claims = {"email": "Cand@x.com"}
        self.assertIn("password", self.google(400, claims))
        self.assertIn("password", self.google(400, claims, password="wrong"))
        self.candidate.refresh_from_db()
        self.assertIsNone(self.candidate.google_id)
        self.assertFalse(self.google(200, claims, password=PASSWORD)["created"])
        self.google(200, claims)
        self.assertIn("id_token", self.google(400, {**claims, "sub": "g-2"}, password=PASSWORD))
        self.candidate.refresh_from_db()
        self.assertTrue(self.candidate.check_password(PASSWORD))

    def test_refused(self):
        self.google(400, {"email_verified": False})
        self.google(400, error=ValueError("bad signature"))
        self.google(503, error=TransportError("offline"))
        with override_settings(GOOGLE_CLIENT_IDS=[]):
            self.google(503)
        self.google()
        User.objects.filter(google_id="g-1").update(is_active=False)
        self.google(403)

    def test_malformed_token_is_a_400(self):
        self.call("post", "/google-login/", {"id_token": "not-a-jwt"}, 400)
