from django.contrib.auth.models import Group, User
from rest_framework import serializers


from rest_framework import serializers
from rest_framework_gis.serializers import GeoFeatureModelSerializer

from .models import Station, StationState, BikeType, Bike, BikeState


class StationStateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StationState
        fields = ["timestamp", "available_bikes", "free_racks"]


class StationSerializer(GeoFeatureModelSerializer):
    history = StationStateSerializer(many=True, read_only=True)

    class Meta:
        model = Station
        geo_field = "location"
        fields = ["uid", "number", "name", "bike_racks", "history"]


class StationSummarySerializer(GeoFeatureModelSerializer):
    class Meta:
        model = Station
        geo_field = "location"
        fields = ["uid", "number", "name", "bike_racks"]


class BikeTypeSerializer(serializers.ModelSerializer):
    parent_type = serializers.StringRelatedField()

    class Meta:
        model = BikeType
        fields = [
            "uid",
            "name",
            "group_id",
            "form_factor_code",
            "parent_type",
            "description",
            "info",
            "warning",
        ]


class BikeStateSerializer(serializers.ModelSerializer):
    station = StationSummarySerializer(read_only=True)

    class Meta:
        model = BikeState
        fields = [
            "timestamp",
            "station",
            "battery_percentage",
            "battery_estimated_range_km",
        ]


class BikeSerializer(serializers.ModelSerializer):
    bike_type = BikeTypeSerializer(read_only=True)
    state = serializers.SerializerMethodField()

    class Meta:
        model = Bike
        fields = ["number", "bike_type", "latest_state"]

    def get_state(self, obj) -> dict | None:
        latest_state = obj.history.first()
        if latest_state is None:
            return None
        return BikeStateSerializer(latest_state, context=self.context).data


class BikeDetailSerializer(BikeSerializer):
    """Full bike with state history — for retrieve views only."""

    history = BikeStateSerializer(many=True, read_only=True)

    class Meta(BikeSerializer.Meta):
        fields = BikeSerializer.Meta.fields + ["history"]
