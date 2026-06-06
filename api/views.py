from django.utils.dateparse import parse_datetime
from django.db.models import Avg, F, Prefetch, Q
from django.db.models.functions import TruncHour, TruncDay

from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView, GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Station, StationState, Bike, BikeState, BikeTypeCount
from .serializers import (
    StationSerializer,
    StationDetailWithStateSerializer,
    StationHistorySerializer,
    StationStateSerializer,
    BikeSerializer,
    BikeDetailWithStateSerializer,
    BikeHistorySerializer,
    StationMinimalSerializer,
)

# ============================================================================
#  Helper
# ============================================================================


def _parse_from_to(request):
    """Return (from_dt, to_dt) parsed from query params, both optional."""
    raw_from = request.query_params.get("from")
    raw_to = request.query_params.get("to")
    dt_from = parse_datetime(raw_from) if raw_from else None
    dt_to = parse_datetime(raw_to) if raw_to else None
    return dt_from, dt_to


def _filter_timestamp_qs(qs, dt_from, dt_to, field="timestamp"):
    if dt_from:
        qs = qs.filter(**{f"{field}__gte": dt_from})
    if dt_to:
        qs = qs.filter(**{f"{field}__lte": dt_to})
    return qs


# ============================================================================
#  Station views
# ============================================================================


class StationListView(ListAPIView):
    """
    GET /stations/?bikes=1&q=search

    List all stations.  By default freestanding bike entries are excluded;
    pass ``?bikes=1`` (or any truthy value) to include them.

    Search with ``?q=`` by station name (case-insensitive contains) or
    station number (exact match if the query is numeric).

    Returns GeoJSON FeatureCollection with latest state per station.
    """

    serializer_class = StationDetailWithStateSerializer

    def get_queryset(self):
        qs = Station.objects.prefetch_related(
            Prefetch(
                "history",
                queryset=StationState.objects.prefetch_related(
                    Prefetch(
                        "bikes",
                        queryset=BikeState.objects.select_related(
                            "bike__bike_type",
                        ),
                    ),
                    "bike_types__bike_type",
                ).order_by("-timestamp")[:1],
                to_attr="latest_state_list",
            )
        ).order_by("uid")

        # Filter freestanding bikes: excluded unless ?bikes is truthy
        bikes_param = self.request.query_params.get("bikes", "").strip()
        if not bikes_param or bikes_param.lower() in ("0", "false", "no"):
            qs = qs.filter(freestanding=False)

        # Search by name or number
        q = self.request.query_params.get("q", "").strip()
        if q:
            search_q = Q(name__icontains=q)
            if q.isdigit():
                search_q |= Q(number=int(q))
            qs = qs.filter(search_q)

        return qs


class StationDetailView(RetrieveAPIView):
    """GET /stations/<uid>/"""

    queryset = Station.objects.all()
    serializer_class = StationSerializer
    lookup_field = "uid"


class StationDetailWithStateView(RetrieveAPIView):
    """GET /stations/<uid>/details/"""

    serializer_class = StationDetailWithStateSerializer
    lookup_field = "uid"

    def get_queryset(self):
        return Station.objects.prefetch_related(
            Prefetch(
                "history",
                queryset=StationState.objects.prefetch_related(
                    Prefetch(
                        "bikes",
                        queryset=BikeState.objects.select_related(
                            "bike__bike_type",
                        ),
                    ),
                    "bike_types__bike_type",
                ).order_by("-timestamp")[:1],
                to_attr="latest_state_list",
            )
        )


class StationHistoryView(RetrieveAPIView):
    """GET /stations/<uid>/history/?from=<dt>&to=<dt>"""

    serializer_class = StationHistorySerializer
    lookup_field = "uid"

    def get_queryset(self):
        dt_from, dt_to = _parse_from_to(self.request)

        states_qs = StationState.objects.prefetch_related(
            Prefetch(
                "bikes",
                queryset=BikeState.objects.select_related("bike__bike_type"),
            ),
            "bike_types__bike_type",
        ).order_by("-timestamp")

        states_qs = _filter_timestamp_qs(states_qs, dt_from, dt_to)

        return Station.objects.prefetch_related(
            Prefetch("history", queryset=states_qs, to_attr="filtered_history")
        )


class StationStatisticsView(APIView):
    """
    GET /stations/<uid>/statistics/?from=<dt>&to=<dt>&bucket=<1h|6h|1d>

    Returns time-bucketed aggregation of bike_count, free_racks, and
    per-bike-type totals.
    """

    ALLOWED_BUCKETS = {"1h", "6h", "1d"}

    def get(self, request, uid):
        bucket = request.query_params.get("bucket", "1h")
        if bucket not in self.ALLOWED_BUCKETS:
            return Response(
                {
                    "detail": f"Invalid bucket. Allowed: {', '.join(sorted(self.ALLOWED_BUCKETS))}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        dt_from, dt_to = _parse_from_to(request)

        # Validate station exists
        try:
            station = Station.objects.get(uid=uid)
        except Station.DoesNotExist:
            return Response(
                {"detail": "Station not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Choose truncation function
        if bucket == "1d":
            trunc_fn = TruncDay("timestamp")
        else:
            # 1h and 6h both truncate to hour; 6h is post-processed
            trunc_fn = TruncHour("timestamp")

        # ------------------------------------------------------------------
        # Aggregate station states
        # ------------------------------------------------------------------
        states_qs = StationState.objects.filter(station=station)
        states_qs = _filter_timestamp_qs(states_qs, dt_from, dt_to)

        state_agg = (
            states_qs.annotate(bucket=trunc_fn)
            .values("bucket")
            .annotate(
                avg_bike_count=Avg("bike_count"),
                avg_free_racks=Avg("free_racks"),
            )
            .order_by("bucket")
        )

        # ------------------------------------------------------------------
        # Aggregate bike type counts
        # ------------------------------------------------------------------
        type_qs = BikeTypeCount.objects.filter(station_state__station=station)
        type_qs = _filter_timestamp_qs(
            type_qs, dt_from, dt_to, field="station_state__timestamp"
        )

        type_agg = (
            type_qs.annotate(
                bucket=(
                    TruncHour("station_state__timestamp")
                    if bucket != "1d"
                    else TruncDay("station_state__timestamp")
                )
            )
            .values("bucket", "bike_type_uid")
            .annotate(avg_total=Avg("total"))
            .order_by("bucket", "bike_type_uid")
        )

        # Index type agg by bucket
        type_by_bucket = {}
        for row in type_agg:
            b = row["bucket"]
            type_by_bucket.setdefault(b, []).append(
                {
                    "bike_type_uid": row["bike_type_uid"],
                    "avg_total": round(row["avg_total"], 2),
                }
            )

        # ------------------------------------------------------------------
        # For 6h buckets, further group hourly buckets into 6-hour windows
        # ------------------------------------------------------------------
        def _snap_to_6h(dt):
            return dt.replace(
                hour=(dt.hour // 6) * 6, minute=0, second=0, microsecond=0
            )

        if bucket == "6h":
            merged_states = {}
            for row in state_agg:
                key = _snap_to_6h(row["bucket"])
                if key not in merged_states:
                    merged_states[key] = {
                        "sum_bike": 0,
                        "sum_racks": 0,
                        "count": 0,
                    }
                merged_states[key]["sum_bike"] += float(row["avg_bike_count"])
                merged_states[key]["sum_racks"] += float(row["avg_free_racks"])
                merged_states[key]["count"] += 1

            merged_types = {}
            for b, entries in type_by_bucket.items():
                key = _snap_to_6h(b)
                merged_types.setdefault(key, {})
                for entry in entries:
                    uid_key = entry["bike_type_uid"]
                    if uid_key not in merged_types[key]:
                        merged_types[key][uid_key] = {"sum": 0, "count": 0}
                    merged_types[key][uid_key]["sum"] += entry["avg_total"]
                    merged_types[key][uid_key]["count"] += 1

            series = []
            for ts in sorted(merged_states):
                info = merged_states[ts]
                by_type = []
                for uid_key, vals in sorted(merged_types.get(ts, {}).items()):
                    by_type.append(
                        {
                            "bike_type_uid": uid_key,
                            "avg_total": round(vals["sum"] / vals["count"], 2),
                        }
                    )
                series.append(
                    {
                        "timestamp": ts.isoformat(),
                        "bike_count": round(info["sum_bike"] / info["count"], 2),
                        "free_racks": round(info["sum_racks"] / info["count"], 2),
                        "by_type": by_type,
                    }
                )
        else:
            series = []
            for row in state_agg:
                series.append(
                    {
                        "timestamp": row["bucket"].isoformat(),
                        "bike_count": round(row["avg_bike_count"], 2),
                        "free_racks": round(row["avg_free_racks"], 2),
                        "by_type": type_by_bucket.get(row["bucket"], []),
                    }
                )

        return Response(
            {"station_uid": station.uid, "bucket": bucket, "series": series}
        )


# ============================================================================
#  Bike views
# ============================================================================


class BikeListView(ListAPIView):
    """
    GET /bikes/?types=71,183&q=search&output=geojson

    List all bikes.  Filter by bike type UID(s) with ``?types=71,183``.
    Search by bike number with ``?q=``.

    Default output is JSON with latest state.  Pass ``?output=geojson`` for a
    GeoJSON FeatureCollection built from each bike's latest known location.
    """

    serializer_class = BikeDetailWithStateSerializer

    def get_queryset(self):
        qs = Bike.objects.select_related("bike_type").prefetch_related(
            Prefetch(
                "history",
                queryset=BikeState.objects.select_related(
                    "station_state__station",
                ).order_by("-timestamp")[:1],
                to_attr="latest_state_list",
            )
        ).order_by("number")

        # Filter by bike type UIDs
        types_param = self.request.query_params.get("types", "").strip()
        if types_param:
            type_uids = [
                int(t) for t in types_param.split(",") if t.strip().isdigit()
            ]
            if type_uids:
                qs = qs.filter(bike_type__uid__in=type_uids)

        # Search by bike number
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(number__icontains=q)

        return qs

    def list(self, request, *args, **kwargs):
        if request.query_params.get("output") == "geojson":
            qs = self.filter_queryset(self.get_queryset())
            page = self.paginate_queryset(qs)
            bikes = page if page is not None else qs
            return Response(self._build_geojson(bikes))
        return super().list(request, *args, **kwargs)

    @staticmethod
    def _build_geojson(bikes):
        from .serializers import BikeTypeSerializer

        features = []
        for bike in bikes:
            latest_state = bike.history.select_related(
                "station_state__station"
            ).order_by("-timestamp").first()

            if latest_state is None or latest_state.location is None:
                continue

            coord = [latest_state.location.x, latest_state.location.y]
            props = {
                "number": bike.number,
                "bike_type": (
                    BikeTypeSerializer(bike.bike_type).data
                    if bike.bike_type
                    else None
                ),
                "timestamp": latest_state.timestamp.isoformat(),
                "battery_percentage": latest_state.battery_percentage,
                "battery_estimated_range_km": latest_state.battery_estimated_range_km,
            }
            if (
                latest_state.station_state is not None
                and latest_state.station_state.station is not None
            ):
                st = latest_state.station_state.station
                props["station"] = {
                    "uid": st.uid,
                    "name": st.name,
                    "number": st.number,
                }

            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": coord},
                    "properties": props,
                }
            )

        return {"type": "FeatureCollection", "features": features}


class BikeDetailView(RetrieveAPIView):
    """GET /bikes/<number>/"""

    queryset = Bike.objects.select_related("bike_type")
    serializer_class = BikeSerializer
    lookup_field = "number"


class BikeDetailWithStateView(RetrieveAPIView):
    """GET /bikes/<number>/details/"""

    serializer_class = BikeDetailWithStateSerializer
    lookup_field = "number"

    def get_queryset(self):
        return Bike.objects.select_related("bike_type").prefetch_related(
            Prefetch(
                "history",
                queryset=BikeState.objects.select_related(
                    "station_state__station",
                ).order_by("-timestamp")[:1],
                to_attr="latest_state_list",
            )
        )


class BikeHistoryView(RetrieveAPIView):
    """
    GET /bikes/<number>/history/?from=<dt>&to=<dt>&output=geojson

    Default response is JSON.  With ``?output=geojson`` the response is a
    GeoJSON FeatureCollection containing:
    * a **Point** feature per bike-state (properties: timestamp, battery, station)
    * a **LineString** feature connecting all points in chronological order
    """

    serializer_class = BikeHistorySerializer
    lookup_field = "number"

    def get_queryset(self):
        dt_from, dt_to = _parse_from_to(self.request)

        history_qs = BikeState.objects.select_related(
            "station_state__station",
        ).order_by("-timestamp")

        history_qs = _filter_timestamp_qs(history_qs, dt_from, dt_to)

        return Bike.objects.select_related("bike_type").prefetch_related(
            Prefetch("history", queryset=history_qs, to_attr="filtered_history")
        )

    def retrieve(self, request, *args, **kwargs):
        if request.query_params.get("output") == "geojson":
            instance = self.get_object()
            return Response(self._build_geojson(instance))
        return super().retrieve(request, *args, **kwargs)

    # ------------------------------------------------------------------
    #  GeoJSON builder
    # ------------------------------------------------------------------

    @staticmethod
    def _build_geojson(bike):
        from .serializers import BikeTypeSerializer

        history = getattr(bike, "filtered_history", [])
        # chronological order for the connecting line
        states = sorted(history, key=lambda s: s.timestamp)

        features = []
        coordinates = []

        for state in states:
            coord = [state.location.x, state.location.y]
            coordinates.append(coord)

            props = {
                "type": "state",
                "timestamp": state.timestamp.isoformat(),
                "battery_percentage": state.battery_percentage,
                "battery_estimated_range_km": state.battery_estimated_range_km,
            }
            if (
                state.station_state is not None
                and state.station_state.station is not None
            ):
                st = state.station_state.station
                props["station"] = {
                    "uid": st.uid,
                    "name": st.name,
                    "number": st.number,
                }

            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": coord},
                    "properties": props,
                }
            )

        if len(coordinates) >= 2:
            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "LineString", "coordinates": coordinates},
                    "properties": {
                        "type": "track",
                        "bike_number": bike.number,
                    },
                }
            )

        return {
            "type": "FeatureCollection",
            "properties": {
                "bike_number": bike.number,
                "bike_type": (
                    BikeTypeSerializer(bike.bike_type).data if bike.bike_type else None
                ),
            },
            "features": features,
        }


# ============================================================================
#  Search views
# ============================================================================

class SearchView(APIView):
    """
    GET /search/?q=<query>
    Returns matching stations and bikes.
    """
    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if not q:
            return Response({"stations": [], "bikes": []})

        # Search stations by name (icontains) or number (exact if numeric)
        station_q = Q(name__icontains=q)
        if q.isdigit():
            station_q |= Q(number=int(q))
        
        stations = Station.objects.filter(station_q)[:10]

        # Search bikes by number (icontains)
        bikes = Bike.objects.select_related("bike_type").filter(number__icontains=q)[:10]

        return Response({
            "stations": StationMinimalSerializer(stations, many=True).data,
            "bikes": BikeSerializer(bikes, many=True).data,
        })
