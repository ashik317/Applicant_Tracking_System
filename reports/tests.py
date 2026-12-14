from datetime import timedelta

from django.utils import timezone

from common.testing import ATSTestCase
from jobs.services import move_application, reject_application


class ReportTests(ATSTestCase):
    def setUp(self):
        super().setUp()
        self.hired = self.make_application()
        self.rejected = self.make_application(self.candidate2)
        move_application(self.hired, self.stages["Interview"], self.recruiter)
        move_application(self.hired, self.stages["Hired"], self.recruiter)
        reject_application(self.rejected, self.recruiter)
        type(self.hired).objects.filter(pk=self.hired.pk).update(
            created_at=timezone.now() - timedelta(days=4)
        )

    def test_overview(self):
        self.login(self.candidate)
        self.call("get", "/report/overview/", expect=403)
        self.login(self.recruiter)
        data = self.call("get", "/report/overview/")
        self.assertEqual(data["applications"], 2)
        self.assertEqual(
            data["applications_by_status"],
            {"active": 0, "hired": 1, "rejected": 1, "withdrawn": 0},
        )
        self.assertEqual(data["average_days_to_hire"], 4.0)
        self.assertEqual(data["jobs_by_status"]["open"], 1)
        today = timezone.localdate()
        self.assertEqual(self.call("get", f"/report/overview/?date_from={today}")["applications"], 1)
        self.call("get", "/report/overview/?company=nonsense", expect=400)

    def test_reports_are_limited_to_managed_companies(self):
        self.login(self.outsider)
        data = self.call("get", f"/report/overview/?company={self.company.alias}")
        self.assertEqual((data["applications"], data["jobs_by_status"]["open"]), (0, 0))
        self.call("get", f"/report/job/{self.job.alias}/funnel/", expect=404)
        self.assertNotIn(b"cand@x.com", self.client.get("/report/applications.csv").content)

    def test_funnel(self):
        self.login(self.recruiter)
        data = self.call("get", f"/report/job/{self.job.alias}/funnel/")
        stages = {s["name"]: (s["current"], s["reached"], s["dropped"]) for s in data["stages"]}
        self.assertEqual(stages, {
            "Applied": (0, 2, 1), "Screening": (0, 0, 0), "Interview": (0, 1, 0),
            "Offer": (0, 0, 0), "Hired": (1, 1, 0),
        })

    def test_csv_export_neutralises_formulas(self):
        self.candidate.first_name = "=1+1"
        self.candidate.save()
        self.login(self.recruiter)
        response = self.client.get("/report/applications.csv")
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        text = response.content.decode("utf-8-sig")
        self.assertIn(",'=1+1,", text)
        self.assertEqual(len(text.strip().splitlines()), 3)
