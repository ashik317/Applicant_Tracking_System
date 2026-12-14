from operator import attrgetter

from rest_framework.permissions import SAFE_METHODS, BasePermission

from common.enums import UserRoleChoices


def is_admin(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.user_type == UserRoleChoices.ADMIN)
    )


def is_recruiter(user):
    return bool(
        user
        and user.is_authenticated
        and user.user_type == UserRoleChoices.RECRUITER
    )


class IsCandidate(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.user_type == UserRoleChoices.CANDIDATE
        )


class IsRecruiterOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_recruiter(request.user) or is_admin(request.user)


class ManagesCompanyOrReadOnly(BasePermission):
    """
    Writes need a recruiter who is a member of the object's company, or an admin.
    The view names the path to the company in `company_attr`
    (None when the object is the company itself).
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return is_recruiter(request.user) or is_admin(request.user)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        path = getattr(view, "company_attr", "company")
        company = attrgetter(path)(obj) if path else obj
        return company.is_managed_by(request.user)
