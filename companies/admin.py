from django.contrib import admin

from companies.models import Company, CompanyDocument, CompanyLocation, Department


class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 0


class CompanyLocationInline(admin.TabularInline):
    model = CompanyLocation
    extra = 0


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["company_name", "industry", "company_size", "hiring_status", "created_at"]
    list_filter = ["industry", "company_size", "hiring_status"]
    search_fields = ["company_name", "contact_email"]
    autocomplete_fields = ["members", "created_by", "updated_by"]
    inlines = [DepartmentInline, CompanyLocationInline]


@admin.register(CompanyDocument)
class CompanyDocumentAdmin(admin.ModelAdmin):
    list_display = ["company", "document_type", "created_at"]
    list_filter = ["document_type"]
    autocomplete_fields = ["company", "created_by", "updated_by"]
