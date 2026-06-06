from django.urls import path

from .views import (
    StationListView,
    StationDetailView,
    StationDetailWithStateView,
    StationHistoryView,
    StationStatisticsView,
    BikeListView,
    BikeDetailView,
    BikeDetailWithStateView,
    BikeHistoryView,
    SearchView,
)

urlpatterns = [
    # stations
    path("stations/", StationListView.as_view(), name="station-list"),
    path("stations/<int:uid>/", StationDetailView.as_view(), name="station-detail"),
    path(
        "stations/<int:uid>/details/",
        StationDetailWithStateView.as_view(),
        name="station-detail-with-state",
    ),
    path(
        "stations/<int:uid>/history/",
        StationHistoryView.as_view(),
        name="station-history",
    ),
    path(
        "stations/<int:uid>/statistics/",
        StationStatisticsView.as_view(),
        name="station-statistics",
    ),
    # bikes
    path("bikes/", BikeListView.as_view(), name="bike-list"),
    path("bikes/<str:number>/", BikeDetailView.as_view(), name="bike-detail"),
    path(
        "bikes/<str:number>/details/",
        BikeDetailWithStateView.as_view(),
        name="bike-detail-with-state",
    ),
    path("bikes/<str:number>/history/", BikeHistoryView.as_view(), name="bike-history"),

    # search
    path("search/", SearchView.as_view(), name="search"),
]

