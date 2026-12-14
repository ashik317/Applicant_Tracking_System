from datetime import timedelta

from django.utils import timezone

from common.testing import ATSTestCase
from interviews.models import Interview


class ScorecardTests(ATSTestCase):
    def setUp(self):
        super().setUp()
        self.application = self.make_application()

    def make_interview(self, application):
        return Interview.objects.create(
            application=application, title="I", scheduled_at=timezone.now() + timedelta(days=1)
        )

    def score(self, expect=201, **kwargs):
        data = {
            "application": str(self.application.alias),
            "recommendation": "yes",
            "criteria": [{"name": "Python", "score": 5}, {"name": "SQL", "score": 2}],
            **kwargs,
        }
        return self.call("post", "/scorecard-list/", data, expect)

    def test_create_and_update(self):
        self.login(self.recruiter)
        data = self.score()
        self.assertEqual(data["average_score"], 3.5)
        self.assertEqual(data["reviewer"]["email"], "rec@x.com")
        url = f"/scorecard-list/{data['alias']}/"
        data = self.call("patch", url, {"criteria": [{"name": "Python", "score": 1}]})
        self.assertEqual((data["average_score"], len(data["criteria"])), (1, 1))

    def test_invalid(self):
        self.login(self.recruiter)
        self.score(400, criteria=[{"name": "Python", "score": 6}])
        self.score(400, criteria=[])
        self.score(400, criteria=[{"name": "A", "score": 1}, {"name": "A", "score": 2}])
        other = self.make_interview(self.make_application(self.candidate2))
        self.score(400, interview=str(other.alias))

    def test_one_scorecard_per_interview_and_reviewer(self):
        interview = str(self.make_interview(self.application).alias)
        self.login(self.recruiter)
        self.score(interview=interview)
        self.score(400, interview=interview)
        self.login(self.admin)
        self.score(interview=interview)

    def test_access(self):
        self.login(self.recruiter)
        url = f"/scorecard-list/{self.score()['alias']}/"
        self.login(self.candidate)
        self.call("get", url, expect=403)
        self.login(self.outsider)
        self.call("get", url, expect=404)
        self.company.members.add(self.outsider)
        self.call("get", url)
        self.call("patch", url, {"recommendation": "no"}, 403)
