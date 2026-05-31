from dataclasses import dataclass
from enum import Enum
from heapq import heappop, heappush
import signal
import time
import logging
from typing import Dict, List, Tuple, cast

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand
from django.conf import settings

from api.integrations.nextbike.client import NextBikeClient
from api.integrations.nextbike.modules.maps.models import Place
from api.models import (
    Station,
    StationState,
    Bike,
    BikeState,
    BikeType,
    BikeTypeCount,
)
from django.db import transaction

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        "Poll the Nextbike live-map endpoint and persist Station, StationState, "
        "Bike, and BikeState snapshots."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--interval",
            type=float,
            default=1.0,
            help="Seconds between polls (default: 1.0)",
        )
        parser.add_argument(
            "--duration",
            type=float,
            default=None,
            help="Total runtime in seconds (default: unlimited)",
        )
        parser.add_argument(
            "--domains",
            type=str,
            default="vw",
            help="Comma-separated Nextbike domain codes (default: vw)",
        )

    def handle(self, *args, **options):
        interval: float = options["interval"]
        duration: float | None = options["duration"]
        domains: list[str] = [d.strip() for d in options["domains"].split(",")]

        client = NextBikeClient(api_key=settings.NEXTBIKE_API_KEY)
        manager = SnapshotManager()

        self.stdout.write("Rebuilding cache from existing data…")
        manager.rebuild_cache()
        self.stdout.write(
            f"Cache ready — {len(manager.station_cache)} stations, "
            f"{len(manager.bike_cache)} bikes."
        )

        shutdown = False

        def _signal_handler(signum, frame):
            nonlocal shutdown
            shutdown = True
            self.stdout.write("\nShutdown signal received, finishing current tick…")

        signal.signal(signal.SIGINT, _signal_handler)
        signal.signal(signal.SIGTERM, _signal_handler)

        self.stdout.write(
            f"Polling domains={domains} every {interval}s"
            + (f" for {duration}s" if duration else " indefinitely")
        )

        start = time.monotonic()
        poll_count = 0
        error_count = 0

        while not shutdown:
            if duration and (time.monotonic() - start) >= duration:
                self.stdout.write("Duration reached, shutting down.")
                break

            tick_start = time.monotonic()

            try:
                countries = client.maps.get_all(domains=domains)
                places: list[Place] = [
                    place
                    for country in countries
                    for city in (country.cities or [])
                    for place in (city.places or [])
                ]
                manager.run_updates(places)
                poll_count += 1
                error_count = 0  # reset consecutive error count on success
                logger.debug("Poll #%d — %d places processed.", poll_count, len(places))

            except Exception as exc:
                error_count += 1
                logger.error(
                    "Poll #%d failed (%s): %s", poll_count + 1, type(exc).__name__, exc
                )

                if error_count >= 10:
                    self.stderr.write(
                        f"10 consecutive errors, aborting. Last error: {exc}"
                    )
                    raise

            elapsed = time.monotonic() - tick_start
            sleep_for = max(0.0, interval - elapsed)
            if sleep_for:
                time.sleep(sleep_for)

        self.stdout.write(self.style.SUCCESS(f"Done. {poll_count} polls completed."))


@dataclass(frozen=True)
class StationStateSnapshot:
    bike_count: int
    free_racks: int


@dataclass(frozen=True)
class StationSnapshot:
    uid: int
    name: str
    number: int
    bike_racks: int
    lon: float
    lat: float


@dataclass(frozen=True)
class BikeStateSnapshot:
    station_uid: int
    battery_percentage: int | None
    battery_estimated_range_km: int | None
    lon: float
    lat: float


@dataclass(frozen=True)
class BikeSnapshot:
    number: str
    bike_type_id: int


class SnapshotManager:

    def __init__(self):
        self.station_cache: Dict[int, int] = {}
        self.station_state_cache: Dict[int, int] = {}
        self.bike_cache: Dict[str, int] = {}
        self.bike_state_cache: Dict[str, int] = {}

    def rebuild_cache(self):
        for station in Station.objects.all():
            snap = StationSnapshot(
                uid=station.uid,
                name=station.name,
                number=station.number,
                bike_racks=station.bike_racks,
                lon=station.location.x,
                lat=station.location.y,
            )
            self.station_cache[station.uid] = hash(snap)

        for ss in StationState.objects.order_by("station_id", "-timestamp").distinct(
            "station_id"
        ):
            snap = StationStateSnapshot(
                bike_count=ss.bike_count,
                free_racks=ss.free_racks,
            )
            self.station_state_cache[ss.station_id] = hash(snap)

        for bike in Bike.objects.all():
            snap = BikeSnapshot(
                number=bike.number,
                bike_type_id=bike.bike_type_id,
            )
            self.bike_cache[bike.number] = hash(snap)

        for bs in (
            BikeState.objects.select_related("station_state")
            .order_by("bike_id", "-timestamp")
            .distinct("bike_id")
        ):
            station_uid = bs.station_state.station_id if bs.station_state else None
            snap = BikeStateSnapshot(
                station_uid=station_uid,
                battery_percentage=bs.battery_percentage,
                battery_estimated_range_km=bs.battery_estimated_range_km,
                lon=bs.location.x if bs.location else None,
                lat=bs.location.y if bs.location else None,
            )
            self.bike_state_cache[bs.bike_id] = hash(snap)

    def run_updates(self, places: List[Place]):
        for place in places:
            station_hash = hash(
                StationSnapshot(
                    uid=place.uid,
                    name=place.name,
                    number=place.number,
                    bike_racks=place.bike_racks,
                    lon=place.lng,
                    lat=place.lat,
                )
            )
            station_state_hash = hash(
                StationStateSnapshot(
                    bike_count=place.bikes,
                    free_racks=place.free_racks,
                )
            )

            if (
                place.uid not in self.station_cache
                or self.station_cache[place.uid] != station_hash
            ):
                Station.objects.update_or_create(
                    uid=place.uid,
                    defaults={
                        "number": place.number,
                        "freestanding": place.bike,
                        "name": place.name,
                        "bike_racks": place.bike_racks,
                        "location": Point(x=place.lng, y=place.lat),
                    },
                )
                self.station_cache[place.uid] = station_hash

            if (
                place.uid not in self.station_state_cache
                or self.station_state_cache[place.uid] != station_state_hash
            ):
                with transaction.atomic():
                    station_state = StationState.objects.create(
                        station_id=place.uid,
                        bike_count=place.bikes,
                        free_racks=place.free_racks,
                        bike_numbers=place.bike_numbers,
                    )
                    BikeTypeCount.objects.bulk_create(
                        [
                            BikeTypeCount(
                                station_state=station_state,
                                bike_type_id=int(bike_type),
                                bike_type_uid=int(bike_type),
                                total=count,
                            )
                            for bike_type, count in (place.bike_types or {}).items()
                        ]
                    )

                self.station_state_cache[place.uid] = station_state_hash

                for bike in place.bike_list or []:
                    battery_percentage = (
                        bike.battery_pack.percentage if bike.battery_pack else None
                    )
                    battery_range = (
                        bike.battery_pack.estimated_range_km
                        if bike.battery_pack
                        else None
                    )

                    bike_hash = hash(
                        BikeSnapshot(
                            number=bike.number,
                            bike_type_id=bike.bike_type,
                        )
                    )
                    bike_state_hash = hash(
                        BikeStateSnapshot(
                            station_uid=place.uid,
                            battery_percentage=battery_percentage,
                            battery_estimated_range_km=battery_range,
                            lon=place.lng,
                            lat=place.lat,
                        )
                    )

                    if (
                        bike.number not in self.bike_cache
                        or self.bike_cache[bike.number] != bike_hash
                    ):
                        Bike.objects.update_or_create(
                            number=bike.number,
                            defaults={"bike_type_id": bike.bike_type},
                        )
                        self.bike_cache[bike.number] = bike_hash

                    if (
                        bike.number not in self.bike_state_cache
                        or self.bike_state_cache[bike.number] != bike_state_hash
                    ):
                        BikeState.objects.create(
                            bike_id=bike.number,
                            station_state=station_state,
                            battery_percentage=battery_percentage,
                            battery_estimated_range_km=battery_range,
                            location=Point(x=place.lng, y=place.lat),
                        )
                        self.bike_state_cache[bike.number] = bike_state_hash
