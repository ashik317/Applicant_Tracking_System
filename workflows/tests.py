from common.testing import ATSTestCase
from workflows.models import Pipeline


class WorkflowTests(ATSTestCase):
    def test_access(self):
        url = f"/pipeline-list/{self.pipeline.alias}/"
        self.login(self.candidate)
        self.call("get", url, expect=403)
        self.login(self.outsider)
        self.call("get", url, expect=404)
        self.call("post", "/stage-list/", {"pipeline": str(self.pipeline.alias), "name": "X"}, 400)

    def test_a_company_has_one_default(self):
        self.login(self.recruiter)
        data = self.call("post", "/pipeline-list/", {
            "company": str(self.company.alias), "name": "Fast", "is_default": True,
            "stages": [{"name": "New", "stage_type": "applied"}, {"name": "Yes", "stage_type": "hired"}],
        }, 201)
        self.assertEqual([s["order"] for s in data["stages"]], [1, 2])
        self.assertEqual(Pipeline.objects.get(company=self.company, is_default=True).name, "Fast")

    def test_stages(self):
        self.login(self.recruiter)
        pipeline = str(self.pipeline.alias)
        self.call("post", "/pipeline-list/", {"company": str(self.company.alias), "name": "E", "stages": []}, 400)
        data = self.call("post", "/stage-list/", {"pipeline": pipeline, "name": "Test task"}, 201)
        self.assertEqual(data["order"], 6)
        self.call("post", "/stage-list/", {"pipeline": pipeline, "name": "Test task"}, 400)
        self.call("delete", f"/stage-list/{data['alias']}/", expect=204)

    def test_stage_and_pipeline_in_use_cannot_be_deleted(self):
        self.make_application()
        self.login(self.recruiter)
        self.call("delete", f"/stage-list/{self.stages['Applied'].alias}/", expect=409)
        self.call("delete", f"/pipeline-list/{self.pipeline.alias}/", expect=409)

    def test_company_with_applications_can_be_deleted(self):
        self.make_application()
        self.login(self.recruiter)
        self.call("delete", f"/company-list/{self.company.alias}/", expect=204)
