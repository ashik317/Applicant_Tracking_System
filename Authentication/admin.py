from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from Authentication.models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # BaseUserAdmin hashes passwords; a plain ModelAdmin would store them as typed.
    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Profile", {"fields": [
            "title", "first_name", "middle_name", "last_name", "phone", "profile_image",
            "address", "city", "state", "country", "zip_code",
        ]}),
        ("Access", {"fields": [
            "user_type", "is_active", "is_staff", "is_superuser", "groups", "user_permissions",
            "google_id",
        ]}),
    ]
    readonly_fields = ["google_id"]
    add_fieldsets = [
        (None, {"fields": [
            "email", "first_name", "last_name", "user_type", "password1", "password2",
        ]}),
    ]
    list_display = [
        'email',
        'first_name',
        'last_name',
        'user_type',
        'is_active',
        'is_staff',
        'phone',
        'city',
        'state',
        'country',
        'zip_code',
        'address',
        'created_at',
        'updated_at',
    ]
    search_fields = [
        'email', 'first_name', 'last_name', 'phone', 'city', 'state', 'country'
    ]
    list_filter =  [
        'is_active',
        'is_staff',
        'is_superuser',
        'user_type',
        'groups',
        'user_permissions',
        'created_at',
        'updated_at',
    ]

    ordering = ['email']

    # Make these fields clickable to go to their edit page
    list_display_links = ['email', 'first_name', 'last_name']

    # Actions for bulk updates
    actions = ['make_users_active', 'make_users_inactive']

    # Action to activate selected users
    def make_users_active(self, request, queryset):
        queryset.update(is_active=True)

    make_users_active.short_description = "Activate selected users"

    # Action to deactivate selected users
    def make_users_inactive(self, request, queryset):
        queryset.update(is_active=False)

    make_users_inactive.short_description = "Deactivate selected users"
