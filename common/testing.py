from unittest import mock

from django.core.files.storage import InMemoryStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from Authentication.models import User
from common.enums import FileTypeChoices, JobStatusChoices, UserRoleChoices
from companies.models import Company
from files.models import CandidateFile
from jobs.models import Job
from jobs.services import submit_application
from workflows.models import Pipeline

PASSWORD = "Str0ng-pass-99"


class ATSTestCase(APITestCase):
    """Two companies with a recruiter each, an open job at the first, two candidates."""

    def setUp(self):
        storage = mock.patch.object(
            CandidateFile._meta.get_field("file"), "storage", InMemoryStorage()
        )
        storage.start()
        self.addCleanup(storage.stop)

        self.admin = self.make_user("admin@x.com", UserRoleChoices.ADMIN)
        self.recruiter = self.make_user("rec@x.com", UserRoleChoices.RECRUITER)
        self.outsider = self.make_user("rec@other.com", UserRoleChoices.RECRUITER)
        self.candidate = self.make_user("cand@x.com")
        self.candidate2 = self.make_user("cand2@x.com")

        self.company = Company.objects.create(company_name="Acme")
        self.company.members.add(self.recruiter)
        self.other_company = Company.objects.create(company_name="Other")
        self.other_company.members.add(self.outsider)

        self.pipeline = Pipeline.objects.default_for(self.company)
        self.stages = {stage.name: stage for stage in self.pipeline.stages.all()}
        self.job = self.make_job()

    def make_user(self, email, user_type=UserRoleChoices.CANDIDATE):
        return User.objects.create_user(
            email, PASSWORD, first_name="F", last_name="L", user_type=user_type
        )

    def make_job(self, **kwargs):
        data = {
            "company": self.company,
            "pipeline": self.pipeline,
            "title": "Python Developer",
            "description": "Build things",
            "status": JobStatusChoices.OPEN,
            **kwargs,
        }
        return Job.objects.create(**data)

    def make_resume(self, owner):
        return CandidateFile.objects.create(
            owner=owner,
            file_type=FileTypeChoices.RESUME,
            file=SimpleUploadedFile("cv.pdf", b"%PDF resume"),
        )

    def make_application(self, candidate=None, job=None):
        candidate = candidate or self.candidate
        return submit_application(
            job=job or self.job, candidate=candidate, resume=self.make_resume(candidate)
        )

    def login(self, user):
        self.client.force_authenticate(user)

    def call(self, method, url, data=None, expect=200, **kwargs):
        kwargs.setdefault("format", "json")
        response = getattr(self.client, method)(url, data, **kwargs)
        body = getattr(response, "data", response)
        self.assertEqual(response.status_code, expect, body)
        return body
