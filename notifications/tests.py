from unittest import mock

from django.core import mail

from common.testing import ATSTestCase
from notifications.models import Notification
from notifications.services import notify
from notifications.tasks import send_email


class NotificationTests(ATSTestCase):
    def make(self, user=None):
        notify([user or self.candidate], "application_updated", "Hello", "Body")
        return Notification.objects.latest("id")

    def test_read(self):
        first = self.make()
        self.make()
        self.login(self.candidate)
        self.assertEqual(self.call("get", "/notification-list/unread-count/")["unread"], 2)
        self.assertTrue(self.call("post", f"/notification-list/{first.alias}/read/")["is_read"])
        for query in ("is_read=false", "is_read=true"):
            self.assertEqual(self.call("get", f"/notification-list/?{query}")["count"], 1)
        unread = self.call("get", "/notification-list/?is_read=false")["results"][0]
        self.assertFalse(unread["is_read"])
        self.call("post", "/notification-list/read-all/")
        self.assertEqual(self.call("get", "/notification-list/unread-count/")["unread"], 0)

    def test_private_to_the_recipient(self):
        notification = self.make()
        self.login(self.admin)
        self.call("get", f"/notification-list/{notification.alias}/", expect=404)

    def test_email(self):
        with mock.patch("notifications.services.send_email.delay") as delay:
            with self.captureOnCommitCallbacks(execute=True):
                self.make()
        delay.assert_called_once_with("cand@x.com", "Hello", "Body")
        send_email("cand@x.com", "Hello", "Body")
        self.assertEqual(mail.outbox[0].to, ["cand@x.com"])
