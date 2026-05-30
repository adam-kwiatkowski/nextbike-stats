import signal
import time
import logging

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand
from django.conf import settings

from api.integrations.nextbike.client import NextBikeClient
from api.models import (
    Station,
    StationState,
    Bike as DjangoBike,
    BikeState,
    BikeType as DjangoBikeType,
    BikeTypeCount,
)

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
        interval = options["interval"]
        duration = options["duration"]
        domains = [d.strip() for d in options["domains"].split(",")]

        api_key = settings.NEXTBIKE_API_KEY
        client = NextBikeClient(api_key=api_key)

        # Graceful shutdown on SIGINT / SIGTERM
        shutdown = False

        def _signal_handler(signum, frame):
            nonlocal shutdown
            shutdown = True
            self.stdout.write("\nShutdown signal received, finishing current tick…")

        signal.signal(signal.SIGINT, _signal_handler)
        signal.signal(signal.SIGTERM, _signal_handler)

        start = time.monotonic()
        poll_count = 0

        self.stdout.write(
            f"Polling domains={domains} every {interval}s " f"for {duration or '∞'}s"
        )

        # Cache bike-type uid → DjangoBikeType for FK lookups
        bike_type_cache: dict[int, DjangoBikeType] = {}

        # Caches to avoid duplicate history inserts
        # station uid -> (bike_count, free_racks, tuple_of_bike_types, tuple_of_bike_numbers)
        station_state_cache: dict[int, tuple[int, int, tuple, tuple]] = {}
        # bike number -> (station_uid, battery_percentage, battery_estimated_range_km)
        bike_state_cache: dict[str, tuple[int | None, int | None, int | None]] = {}

        while not shutdown:
            elapsed = time.monotonic() - start
            if duration and elapsed >= duration:
                break

            tick_start = time.monotonic()

            try:
                countries = client.maps.get_all(domains=domains)
            except Exception as e:
                logger.error(f"Fetch error: {e}")
                time.sleep(interval)
                continue

            poll_count += 1

            stations_upserted = 0
            station_states_created = 0
            bikes_upserted = 0
            bike_states_created = 0

            for country in countries:
                for city in country.cities or []:
                    for place in city.places or []:
                        if place.uid is None:
                            continue

                        # ---- Station ----
                        station, _ = Station.objects.update_or_create(
                            uid=place.uid,
                            defaults={
                                "number": place.number or 0,
                                "name": place.name or "",
                                "location": Point(
                                    place.lng or 0.0,
                                    place.lat or 0.0,
                                    srid=4326,
                                ),
                                "bike_racks": place.bike_racks or 0,
                            },
                        )
                        if place.number is None:
                            print(place)
                        stations_upserted += 1

                        # ---- StationState ----
                        current_bikes = place.bikes or 0
                        current_racks = place.free_racks or 0
                        current_bike_types = tuple(
                            sorted((place.bike_types or {}).items())
                        )
                        current_bike_numbers = tuple(
                            sorted(
                                b.number for b in (place.bike_list or []) if b.number
                            )
                        )
                        current_station_state = (
                            current_bikes,
                            current_racks,
                            current_bike_types,
                            current_bike_numbers,
                        )

                        last_station_state = station_state_cache.get(place.uid)
                        if last_station_state != current_station_state:
                            create_station_state = True
                            if last_station_state is None:
                                latest_state = (
                                    StationState.objects.filter(station_details=station)
                                    .prefetch_related("bike_types")
                                    .first()
                                )
                                if latest_state and (
                                    latest_state.bike_count,
                                    latest_state.free_racks,
                                ) == (current_bikes, current_racks):
                                    db_bike_types = tuple(
                                        sorted(
                                            (str(c.bike_type_uid), c.total)
                                            for c in latest_state.bike_types.all()
                                        )
                                    )
                                    db_bike_numbers = tuple(
                                        sorted(latest_state.bike_numbers or [])
                                    )
                                    if (
                                        db_bike_types == current_bike_types
                                        and db_bike_numbers == current_bike_numbers
                                    ):
                                        create_station_state = False

                            if create_station_state:
                                new_state = StationState.objects.create(
                                    station_details=station,
                                    bike_count=current_bikes,
                                    free_racks=current_racks,
                                    bike_numbers=list(current_bike_numbers),
                                )
                                station_states_created += 1

                                counts = []
                                for bt_uid_str, total in current_bike_types:
                                    bt_uid = int(bt_uid_str)
                                    bike_type_fk = None
                                    if bt_uid not in bike_type_cache:
                                        bike_type_cache[bt_uid] = (
                                            DjangoBikeType.objects.filter(
                                                uid=bt_uid
                                            ).first()
                                        )
                                    bike_type_fk = bike_type_cache[bt_uid]

                                    counts.append(
                                        BikeTypeCount(
                                            station=new_state,
                                            bike_type=bike_type_fk,
                                            bike_type_uid=bt_uid,
                                            total=total,
                                        )
                                    )
                                if counts:
                                    BikeTypeCount.objects.bulk_create(counts)

                            station_state_cache[place.uid] = current_station_state

                        # ---- Bikes from bike_list ----
                        for api_bike in place.bike_list or []:
                            if not api_bike.number:
                                continue

                            # Resolve bike_type FK (cached)
                            bike_type_fk = None
                            if api_bike.bike_type is not None:
                                if api_bike.bike_type not in bike_type_cache:
                                    bike_type_cache[api_bike.bike_type] = (
                                        DjangoBikeType.objects.filter(
                                            uid=api_bike.bike_type
                                        ).first()
                                    )
                                bike_type_fk = bike_type_cache[api_bike.bike_type]

                            bike, _ = DjangoBike.objects.update_or_create(
                                number=api_bike.number,
                                defaults={"bike_type": bike_type_fk},
                            )
                            bikes_upserted += 1

                            # ---- BikeState ----
                            battery_pct = None
                            battery_range = None
                            if api_bike.battery_pack:
                                battery_pct = api_bike.battery_pack.percentage
                                battery_range = api_bike.battery_pack.estimated_range_km

                            current_bike_state = (
                                station.uid,
                                battery_pct,
                                battery_range,
                            )
                            last_bike_state = bike_state_cache.get(api_bike.number)

                            if last_bike_state != current_bike_state:
                                create_bike_state = True
                                if last_bike_state is None:
                                    latest_bike_state = BikeState.objects.filter(
                                        bike=bike
                                    ).first()
                                    if (
                                        latest_bike_state
                                        and (
                                            latest_bike_state.station_id,
                                            latest_bike_state.battery_percentage,
                                            latest_bike_state.battery_estimated_range_km,
                                        )
                                        == current_bike_state
                                    ):
                                        create_bike_state = False

                                # if create_bike_state:
                                #     BikeState.objects.create(
                                #         bike=bike,
                                #         station=,
                                #         battery_percentage=battery_pct,
                                #         battery_estimated_range_km=battery_range,
                                #     )
                                #     bike_states_created += 1

                                bike_state_cache[api_bike.number] = current_bike_state

            logger.debug(
                f"Poll #{poll_count}: "
                f"stations={stations_upserted} station_states={station_states_created} "
                f"bikes={bikes_upserted} bike_states={bike_states_created}"
            )

            # Sleep for the remainder of the interval
            tick_elapsed = time.monotonic() - tick_start
            sleep_time = max(0.0, interval - tick_elapsed)
            if sleep_time > 0 and not shutdown:
                time.sleep(sleep_time)

        total = time.monotonic() - start
        self.stdout.write(
            self.style.SUCCESS(f"Stopped after {total:.0f}s ({poll_count} polls)")
        )
