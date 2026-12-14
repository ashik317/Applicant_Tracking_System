from django.urls import path
from companies.views import (
    CompanyListCreateAPIView,
    CompanyMemberDestroyAPIView,
    CompanyMemberListCreateAPIView,
    CompanyRetrieveUpdateDestroyAPIView,
    DepartmentListCreateAPIView,
    DepartmentRetrieveUpdateDestroyAPIView,
    DocumentListCreateAPIView,
    DocumentRetrieveUpdateDestroyAPIView,
    LocationListCreateAPIView,
    LocationRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("company-list/", CompanyListCreateAPIView.as_view(), name="company-list-create"),
    path("company-list/<uuid:alias>/", CompanyRetrieveUpdateDestroyAPIView.as_view(), name="company-detail"),
    path("company-list/<uuid:alias>/members/", CompanyMemberListCreateAPIView.as_view(), name="company-members"),
    path(
        "company-list/<uuid:alias>/members/<uuid:user_alias>/",
        CompanyMemberDestroyAPIView.as_view(),
        name="company-member-detail",
    ),
    path("department-list/", DepartmentListCreateAPIView.as_view(), name="department-list-create"),
    path("department-list/<int:pk>/", DepartmentRetrieveUpdateDestroyAPIView.as_view(), name="department-detail"),
    path("location-list/", LocationListCreateAPIView.as_view(), name="location-list-create"),
    path("location-list/<int:pk>/", LocationRetrieveUpdateDestroyAPIView.as_view(), name="location-detail"),
    path("document-list/", DocumentListCreateAPIView.as_view(), name="document-list-create"),
    path("document-list/<uuid:alias>/", DocumentRetrieveUpdateDestroyAPIView.as_view(), name="document-detail"),
]
