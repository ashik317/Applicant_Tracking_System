from datetime import timedelta

from django.utils import timezone

from common.testing import ATSTestCase
from interviews.models import Interview
from interviews.tasks import send_interview_reminders
from notifications.models import Notification


class InterviewTests(ATSTestCase):
    def setUp(self):
        super().setUp()
        self.application = self.make_application()
        self.start = timezone.now() + timedelta(days=3)

    def schedule(self, expect=201, **kwargs):
        data = {
            "application": str(self.application.alias),
            "title": "Tech round",
            "scheduled_at": self.start.isoformat(),
            "interviewers": [str(self.recruiter.alias)],
            "notes": "secret",
            **kwargs,
        }
        return self.call("post", "/interview-list/", data, expect)

    def sent(self, kind, user=None):
        return Notification.objects.filter(
            notification_type=kind, recipient=user or self.candidate
        ).count()

    def test_schedule(self):
        self.login(self.recruiter)
        self.schedule()
        self.assertEqual(self.sent("interview_scheduled"), 1)
        self.assertEqual(self.sent("interview_scheduled", self.recruiter), 1)
        self.assertFalse(Notification.objects.filter(message__contains="secret").exists())

    def test_invalid(self):
        self.login(self.recruiter)
        self.schedule(400, scheduled_at=(timezone.now() - timedelta(hours=1)).isoformat())
        self.schedule(400, interviewers=[str(self.outsider.alias)])
        self.schedule(400, duration_minutes=0)
        self.login(self.outsider)
        self.schedule(400)
        self.login(self.candidate)
        self.schedule(403)

    def test_interviewer_conflict(self):
        self.login(self.recruiter)
        self.schedule()
        self.schedule(400, scheduled_at=(self.start + timedelta(minutes=30)).isoformat())
        self.schedule(scheduled_at=(self.start + timedelta(minutes=60)).isoformat())

    def test_candidate_view_hides_internal_data(self):
        self.login(self.recruiter)
        url = f"/interview-list/{self.schedule()['alias']}/"
        self.login(self.candidate)
        data = self.call("get", url)
        self.assertNotIn("notes", data)
        self.assertNotIn("interviewers", data)
        self.call("patch", url, {"status": "cancelled"}, 403)
        for user in (self.candidate2, self.outsider):
            self.login(user)
            self.call("get", url, expect=404)

    def test_update_notifications(self):
        self.login(self.recruiter)
        url = f"/interview-list/{self.schedule()['alias']}/"
        self.call("patch", url, {"notes": "more"})
        self.assertEqual(self.sent("interview_updated"), 0)
        self.call("patch", url, {"scheduled_at": (self.start + timedelta(hours=1)).isoformat()})
        self.assertEqual(self.sent("interview_updated"), 1)
        self.call("patch", url, {"status": "cancelled"})
        self.assertEqual(self.sent("interview_cancelled"), 1)

    def test_reminder_is_sent_once_and_again_after_a_move(self):
        self.login(self.recruiter)
        soon = timezone.now() + timedelta(hours=5)
        alias = self.schedule(scheduled_at=soon.isoformat())["alias"]
        self.schedule(title="Later")
        self.assertEqual(send_interview_reminders(), 1)
        self.assertEqual(send_interview_reminders(), 0)
        self.assertEqual(self.sent("interview_reminder"), 1)
        self.call("patch", f"/interview-list/{alias}/", {
            "scheduled_at": (soon + timedelta(hours=2)).isoformat()
        })
        self.assertIsNone(Interview.objects.get(alias=alias).reminder_sent_at)
        self.assertEqual(send_interview_reminders(), 1)
