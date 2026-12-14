from datetime import timedelta

from django.utils import timezone

from common.testing import ATSTestCase
from jobs.models import Job
from jobs.tasks import close_expired_jobs
from notifications.models import Notification
from workflows.models import Pipeline, Stage


class JobTests(ATSTestCase):
    def test_public_sees_only_jobs_that_accept_applications(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        self.make_job(title="Draft", status="draft")
        self.make_job(title="Late", deadline=yesterday)
        self.make_job(title="Today", deadline=timezone.localdate())
        titles = {job["title"] for job in self.call("get", "/job-list/")["results"]}
        self.assertEqual(titles, {"Python Developer", "Today"})
        self.login(self.recruiter)
        self.assertEqual(self.call("get", "/job-list/")["count"], 4)
        self.login(self.outsider)
        self.assertEqual(self.call("get", "/job-list/")["count"], 2)

    def test_filters(self):
        self.make_job(title="Go", skills=["Go", "Docker"], salary_min=100, salary_max=200)
        for query, count in [
            ("skill=docker", 1), ("skill=rust", 0), ("salary_at_least=150", 1),
            ("salary_at_least=201", 0), ("search=python", 1),
            (f"company={self.company.alias}", 2), (f"company={self.other_company.alias}", 0),
        ]:
            self.assertEqual(self.call("get", f"/job-list/?{query}")["count"], count, query)

    def test_create(self):
        data = {"company": str(self.other_company.alias), "title": "T", "description": "D", "status": "open"}
        self.call("post", "/job-list/", data, 401)
        self.login(self.candidate)
        self.call("post", "/job-list/", data, 403)
        self.login(self.recruiter)
        self.call("post", "/job-list/", data, 400)
        self.login(self.outsider)
        self.call("post", "/job-list/", {**data, "salary_min": 5, "salary_max": 1}, 400)
        self.call("post", "/job-list/", {**data, "pipeline": str(self.pipeline.alias)}, 400)
        created = self.call("post", "/job-list/", data, 201)
        self.assertIsNotNone(created["published_at"])
        self.assertEqual(Job.objects.get(alias=created["alias"]).pipeline.stages.count(), 5)
        self.call("patch", f"/job-list/{self.job.alias}/", {"title": "X"}, 403)

    def test_expired_jobs_close(self):
        job = self.make_job(deadline=timezone.localdate() - timedelta(days=1))
        self.assertEqual(close_expired_jobs(), 1)
        job.refresh_from_db()
        self.assertEqual(job.status, "closed")


class ApplicationTests(ATSTestCase):
    def apply(self, expect=201, job=None, resume=None):
        resume = resume or self.make_resume(self.candidate)
        return self.call("post", "/application-list/", {
            "job": str((job or self.job).alias), "resume": str(resume.alias),
        }, expect)

    def act(self, application, action, data=None, expect=200):
        return self.call("post", f"/application-list/{application.alias}/{action}/", data, expect)

    def move(self, application, stage, expect=200):
        return self.act(application, "move", {"stage": str(self.stages[stage].alias), "note": "secret"}, expect)

    def test_apply(self):
        self.login(self.candidate)
        self.assertEqual(self.apply()["stage"]["name"], "Applied")
        self.apply(400)
        self.assertEqual(Notification.objects.filter(recipient=self.recruiter).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.candidate).count(), 1)

    def test_cannot_apply(self):
        self.login(self.candidate)
        self.apply(400, job=self.make_job(status="closed"))
        self.apply(400, resume=self.make_resume(self.candidate2))
        self.login(self.recruiter)
        self.apply(403)

    def test_visibility(self):
        application = self.make_application()
        url = f"/application-list/{application.alias}/"
        for user, code in [
            (self.candidate, 200), (self.recruiter, 200), (self.admin, 200),
            (self.candidate2, 404), (self.outsider, 404),
        ]:
            self.login(user)
            self.call("get", url, expect=code)
        self.login(self.candidate)
        self.call("get", url + "history/", expect=403)

    def test_move_to_hired_and_back(self):
        application = self.make_application()
        self.login(self.recruiter)
        self.move(application, "Applied", 400)
        self.move(application, "Interview")
        data = self.move(application, "Hired")
        self.assertEqual(data["status"], "hired")
        self.assertIsNotNone(data["closed_at"])
        data = self.move(application, "Offer")
        self.assertEqual((data["status"], data["closed_at"]), ("active", None))
        history = self.call("get", f"/application-list/{application.alias}/history/")
        self.assertEqual(history["count"], 4)
        self.assertEqual(history["results"][1]["note"], "secret")
        self.assertFalse(Notification.objects.filter(message__contains="secret").exists())

    def test_stage_of_another_pipeline(self):
        other = Pipeline.objects.default_for(self.other_company).stages.first()
        application = self.make_application()
        self.login(self.recruiter)
        self.act(application, "move", {"stage": str(other.alias)}, 400)

    def test_reject_and_reopen(self):
        application = self.make_application()
        self.login(self.outsider)
        self.act(application, "reject", expect=404)
        self.login(self.candidate)
        self.act(application, "reject", expect=403)
        self.login(self.recruiter)
        self.assertEqual(self.act(application, "reject")["status"], "rejected")
        self.act(application, "reject", expect=400)
        self.assertEqual(self.move(application, "Applied")["status"], "active")

    def test_withdraw(self):
        application = self.make_application()
        self.login(self.recruiter)
        self.act(application, "withdraw", expect=404)
        self.login(self.candidate)
        self.act(application, "withdraw")
        self.act(application, "withdraw", expect=400)
        self.login(self.recruiter)
        self.move(application, "Offer", 400)

    def test_pipeline_is_fixed_once_there_are_applications(self):
        pipeline = Pipeline.objects.create(company=self.company, name="B")
        Stage.objects.create(pipeline=pipeline, name="S")
        self.login(self.recruiter)
        url = f"/job-list/{self.job.alias}/"
        self.make_application()
        self.call("patch", url, {"pipeline": str(pipeline.alias)}, 400)
        self.call("patch", url, {"title": "Renamed"})
