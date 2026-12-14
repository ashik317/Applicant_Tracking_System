from django.core.files.uploadedfile import SimpleUploadedFile

from common.testing import ATSTestCase


class CompanyTests(ATSTestCase):
    def test_creator_manages_the_company(self):
        self.login(self.recruiter)
        data = self.call(
            "post", "/company-list/",
            {"company_name": "Mine", "contact_phone": "+8801712345678"}, 201,
        )
        self.assertEqual(data["contact_phone"], "+8801712345678")
        self.call("patch", f"/company-list/{data['alias']}/", {"location": "Dhaka"})

    def test_candidate_can_only_read(self):
        self.call("get", "/company-list/", expect=401)
        self.login(self.candidate)
        self.call("get", "/company-list/")
        self.call("post", "/company-list/", {"company_name": "No"}, 403)
        self.call("delete", f"/company-list/{self.company.alias}/", expect=403)

    def test_other_recruiter_cannot_write(self):
        self.login(self.outsider)
        url = f"/company-list/{self.company.alias}/"
        self.call("patch", url, {"location": "X"}, 403)
        self.call("delete", url, expect=403)
        self.call("get", url + "members/", expect=404)
        alias = str(self.company.alias)
        self.call("post", "/department-list/", {"company": alias, "name": "X"}, 400)

    def test_members(self):
        self.login(self.recruiter)
        url = f"/company-list/{self.company.alias}/members/"
        self.call("delete", f"{url}{self.recruiter.alias}/", expect=400)
        self.call("post", url, {"email": "cand@x.com"}, 400)
        self.call("post", url, {"email": "rec@other.com"}, 201)
        members = {str(m["alias"]) for m in self.call("get", url)}
        self.assertEqual(members, {str(self.recruiter.alias), str(self.outsider.alias)})
        self.call("delete", f"{url}{self.outsider.alias}/", expect=204)

    def test_departments_and_locations(self):
        self.login(self.recruiter)
        alias = str(self.company.alias)
        data = self.call("post", "/department-list/", {"company": alias, "name": "Eng"}, 201)
        self.call("patch", f"/department-list/{data['id']}/", {"description": "Engineering"})
        self.call("post", "/location-list/", {"company": alias, "city": "Dhaka", "country": "BD"}, 201)
        listing = self.call("get", f"/location-list/?company__alias={self.other_company.alias}")
        self.assertEqual(listing["count"], 0)

    def test_wrong_document_type_is_a_400(self):
        self.login(self.recruiter)
        self.call("post", "/document-list/", {
            "company": str(self.company.alias),
            "document": SimpleUploadedFile("run.exe", b"x"),
        }, 400, format="multipart")
