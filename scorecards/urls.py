from django.urls import path

from scorecards.views import (
    ScorecardListCreateAPIView,
    ScorecardRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("scorecard-list/", ScorecardListCreateAPIView.as_view(), name="scorecard-list-create"),
    path("scorecard-list/<uuid:alias>/", ScorecardRetrieveUpdateDestroyAPIView.as_view(), name="scorecard-detail"),
]
