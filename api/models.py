from django.contrib.gis.db import models


class Station(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    freestanding = models.BooleanField(default=False)

    uid = models.PositiveIntegerField(unique=True, primary_key=True)
    number = models.PositiveIntegerField()
    name = models.CharField(max_length=2048)
    location = models.PointField()

    bike_racks = models.PositiveIntegerField(default=0)


class StationState(models.Model):
    station = models.ForeignKey(
        Station, on_delete=models.CASCADE, related_name="history"
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    bike_count = models.PositiveIntegerField(default=0)
    free_racks = models.PositiveIntegerField(default=0)
    bike_numbers = models.JSONField(default=list)

    class Meta:
        ordering = ["-timestamp"]


class BikeType(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    name = models.CharField(max_length=1024)
    uid = models.PositiveIntegerField(unique=True, primary_key=True)
    group_id = models.PositiveIntegerField()
    form_factor_code = models.CharField(max_length=1024)
    parent_type = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True
    )

    description = models.TextField()
    info = models.TextField()
    warning = models.TextField()


class Bike(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    number = models.CharField(max_length=32, unique=True, primary_key=True)
    bike_type = models.ForeignKey(
        BikeType, on_delete=models.SET_NULL, null=True, blank=True
    )


class BikeState(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    bike = models.ForeignKey(Bike, on_delete=models.CASCADE, related_name="history")
    station_state = models.ForeignKey(
        StationState,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bikes",
    )

    battery_percentage = models.PositiveSmallIntegerField(null=True, blank=True)
    battery_estimated_range_km = models.PositiveIntegerField(null=True, blank=True)
    location = models.PointField()

    class Meta:
        ordering = ["-timestamp"]


class BikeTypeCount(models.Model):
    station_state = models.ForeignKey(
        StationState, on_delete=models.CASCADE, related_name="bike_types"
    )
    bike_type = models.ForeignKey(
        BikeType, on_delete=models.SET_NULL, null=True, blank=True
    )
    total = models.PositiveIntegerField()
    bike_type_uid = models.PositiveIntegerField()

    class Meta:
        unique_together = ("station_state", "bike_type_uid")
