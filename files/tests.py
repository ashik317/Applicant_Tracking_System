from django.core.files.uploadedfile import SimpleUploadedFile

from common.testing import ATSTestCase
from files.models import MAX_FILE_SIZE


class FileTests(ATSTestCase):
    def upload(self, name="cv.pdf", content=b"data", expect=201, **data):
        return self.call(
            "post", "/file-list/", {"file": SimpleUploadedFile(name, content), **data},
            expect, format="multipart",
        )

    def test_upload_rules(self):
        self.login(self.candidate)
        data = self.upload()
        self.assertEqual((data["original_name"], data["size"]), ("cv.pdf", 4))
        self.assertNotIn("file", data)
        self.upload("cv.exe", expect=400)
        self.upload("cv.png", expect=400)
        self.upload("cert.png", file_type="certificate")
        self.upload(content=b"x" * (MAX_FILE_SIZE + 1), expect=400)

    def test_download_access(self):
        resume = self.make_resume(self.candidate)
        url = f"/file-list/{resume.alias}/download/"
        self.call("get", url, expect=401)
        self.login(self.recruiter)
        self.call("get", url, expect=404)
        self.login(self.candidate)
        self.call("post", "/application-list/", {"job": str(self.job.alias), "resume": str(resume.alias)}, 201)
        for user, code in [
            (self.candidate, 200), (self.recruiter, 200), (self.admin, 200),
            (self.outsider, 404), (self.candidate2, 404),
        ]:
            self.login(user)
            response = self.client.get(url)
            self.assertEqual(response.status_code, code, user.email)
            if code == 200:
                self.assertEqual(b"".join(response.streaming_content), b"%PDF resume")

    def test_delete(self):
        self.login(self.candidate)
        unused = self.make_resume(self.candidate)
        storage, name = unused.file.storage, unused.file.name
        self.assertTrue(storage.exists(name))
        with self.captureOnCommitCallbacks(execute=True):
            self.call("delete", f"/file-list/{unused.alias}/", expect=204)
        self.assertFalse(storage.exists(name))

        submitted = self.make_application().resume
        self.call("delete", f"/file-list/{submitted.alias}/", expect=409)
        self.call("delete", f"/user/{self.candidate.alias}/", expect=204)
