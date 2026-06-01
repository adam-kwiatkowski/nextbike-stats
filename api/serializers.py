from rest_framework import serializers
from rest_framework_gis.serializers import GeoFeatureModelSerializer

from .models import Station, StationState, BikeType, Bike, BikeState, BikeTypeCount


# ---------------------------------------------------------------------------
# BikeType — flat, parent_type_uid comes from the FK column directly
# ---------------------------------------------------------------------------
class BikeTypeSerializer(serializers.ModelSerializer):
    parent_type_uid = serializers.IntegerField(source="parent_type_id", allow_null=True)

    class Meta:
        model = BikeType
        fields = [
            "uid",
            "name",
            "group_id",
            "form_factor_code",
            "parent_type_uid",
            "description",
            "info",
            "warning",
        ]


# ---------------------------------------------------------------------------
# Station — base, reused by detail / history views
# ---------------------------------------------------------------------------
class StationSerializer(GeoFeatureModelSerializer):
    class Meta:
        model = Station
        geo_field = "location"
        fields = ["uid", "number", "name", "location", "bike_racks", "freestanding"]


# ---------------------------------------------------------------------------
# BikeTypeCount
# ---------------------------------------------------------------------------
class BikeTypeCountSerializer(serializers.ModelSerializer):
    bike_type = BikeTypeSerializer(read_only=True)

    class Meta:
        model = BikeTypeCount
        fields = ["bike_type_uid", "total", "bike_type"]


# ---------------------------------------------------------------------------
# Bike (nested inside BikeState)
# ---------------------------------------------------------------------------
class BikeNestedSerializer(serializers.ModelSerializer):
    bike_type = BikeTypeSerializer(read_only=True)

    class Meta:
        model = Bike
        fields = ["number", "bike_type"]


# ---------------------------------------------------------------------------
# BikeState — used inside station snapshots
# ---------------------------------------------------------------------------
class BikeStateSerializer(serializers.ModelSerializer):
    bike = BikeNestedSerializer(read_only=True)

    class Meta:
        model = BikeState
        fields = [
            "timestamp",
            "battery_percentage",
            "battery_estimated_range_km",
            "location",
            "bike",
        ]


# ---------------------------------------------------------------------------
# BikeState with station context — used in bike history
# ---------------------------------------------------------------------------
class StationMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Station
        fields = ["uid", "name", "number"]


class BikeStateWithStationSerializer(BikeStateSerializer):
    station = serializers.SerializerMethodField()

    class Meta(BikeStateSerializer.Meta):
        fields = [f for f in BikeStateSerializer.Meta.fields if f != "bike"] + [
            "station"
        ]

    def get_station(self, obj):
        if obj.station_state is not None:
            return StationMinimalSerializer(obj.station_state.station).data
        return None


# ---------------------------------------------------------------------------
# StationState — full snapshot
# ---------------------------------------------------------------------------
class StationStateSerializer(serializers.ModelSerializer):
    bikes = BikeStateSerializer(many=True, read_only=True)
    bike_types = BikeTypeCountSerializer(many=True, read_only=True)

    class Meta:
        model = StationState
        fields = [
            "timestamp",
            "bike_count",
            "free_racks",
            "bike_numbers",
            "bikes",
            "bike_types",
        ]


# ---------------------------------------------------------------------------
# Bike — top-level (for /bikes/<number>/)
# ---------------------------------------------------------------------------
class BikeSerializer(serializers.ModelSerializer):
    bike_type = BikeTypeSerializer(read_only=True)

    class Meta:
        model = Bike
        fields = ["number", "created_at", "updated_at", "bike_type"]


# ---------------------------------------------------------------------------
# Compound serializers for views that inject extra data
# ---------------------------------------------------------------------------
class StationDetailWithStateSerializer(StationSerializer):
    """Station + its latest StationState snapshot."""

    latest_state = serializers.SerializerMethodField()

    class Meta(StationSerializer.Meta):
        fields = StationSerializer.Meta.fields + ["latest_state"]

    def get_latest_state(self, obj):
        states = getattr(obj, "latest_state_list", [])
        if states:
            return StationStateSerializer(states[0]).data
        return None


class StationHistorySerializer(StationSerializer):
    """Station + filtered list of StationState snapshots."""

    history = serializers.SerializerMethodField()

    class Meta(StationSerializer.Meta):
        fields = StationSerializer.Meta.fields + ["history"]

    def get_history(self, obj):
        history = getattr(obj, "filtered_history", [])
        return StationStateSerializer(history, many=True).data


class BikeDetailWithStateSerializer(BikeSerializer):
    """Bike + its latest BikeState (with station context)."""

    latest_state = serializers.SerializerMethodField()

    class Meta(BikeSerializer.Meta):
        fields = BikeSerializer.Meta.fields + ["latest_state"]

    def get_latest_state(self, obj):
        states = getattr(obj, "latest_state_list", [])
        if states:
            return BikeStateWithStationSerializer(states[0]).data
        return None


class BikeHistorySerializer(BikeSerializer):
    """Bike + filtered list of BikeState entries (with station context)."""

    history = serializers.SerializerMethodField()

    class Meta(BikeSerializer.Meta):
        fields = BikeSerializer.Meta.fields + ["history"]

    def get_history(self, obj):
        history = getattr(obj, "filtered_history", [])
        return BikeStateWithStationSerializer(history, many=True).data
