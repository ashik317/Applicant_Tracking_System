from django.db import migrations


def forwards(apps, schema_editor):
    Company = apps.get_model("companies", "Company")
    # These were integers with a default of 0, which meant "not given".
    for field in ("contact_phone", "tax_id", "registration_number"):
        Company.objects.filter(**{field: "0"}).update(**{field: None})
    # Until now a company's only link to a person was its creator.
    for company in Company.objects.filter(
        created_by__isnull=False, created_by__user_type="RECRUITER"
    ).iterator():
        company.members.add(company.created_by_id)


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0002_company_members_alter_company_contact_phone_and_more"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
