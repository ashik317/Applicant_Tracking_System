from django.contrib import admin
from django.urls import reverse

from common.testing import PASSWORD, ATSTestCase
from companies.models import Company


class CommonTests(ATSTestCase):
    def test_request_ip_is_stored(self):
        self.login(self.recruiter)
        self.call("post", "/company-list/", {"company_name": "IP Co"}, 201, REMOTE_ADDR="10.1.2.3")
        self.assertEqual(Company.objects.get(company_name="IP Co").user_ip, "10.1.2.3")

    def test_deleting_a_user_keeps_what_they_created(self):
        company = Company.objects.create(company_name="Kept", created_by=self.recruiter)
        self.recruiter.delete()
        company.refresh_from_db()
        self.assertIsNone(company.created_by)

    def test_schema_and_docs_render(self):
        for name in ("schema", "swagger-ui", "redoc"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_every_admin_page_opens(self):
        self.make_application()
        superuser = type(self.admin).objects.create_superuser(
            "root@x.com", PASSWORD, first_name="R", last_name="T"
        )
        self.client.force_login(superuser)
        for model in admin.site._registry:
            base = f"admin:{model._meta.app_label}_{model._meta.model_name}"
            response = self.client.get(reverse(f"{base}_changelist"))
            self.assertEqual(response.status_code, 200, base)
            obj = model._default_manager.first()
            if obj:
                response = self.client.get(reverse(f"{base}_change", args=[obj.pk]))
                self.assertEqual(response.status_code, 200, base)
