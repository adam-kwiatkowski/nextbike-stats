import time
import hashlib
import json
from datetime import datetime
from collections import defaultdict
from typing import Optional

from client import NextBikeClient
from nextbike.modules.maps.models import Country, Place


def global_fingerprint(country: Country) -> str:
    state = {
        city.uid: {
            place.uid: {
                "bikes": place.bikes,
                "booked_bikes": place.booked_bikes,
                "free_racks": place.free_racks,
                "bike_numbers": sorted(place.bike_numbers or []),
            }
            for place in (city.places or [])
        }
        for city in (country.cities or [])
    }
    return hashlib.md5(json.dumps(state, sort_keys=True).encode()).hexdigest()


def place_fingerprint(place: Place) -> tuple[str, dict]:
    data = {
        "bikes": place.bikes,
        "booked_bikes": place.booked_bikes,
        "free_racks": place.free_racks,
        "bike_numbers": sorted(place.bike_numbers or []),
    }
    h = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return h, data


def format_diff(prev: dict, curr: dict) -> str:
    parts = []
    for key in curr:
        old, new = prev.get(key), curr[key]
        if old == new:
            continue
        if key == "bike_numbers":
            arrived = set(new) - set(old or [])
            left = set(old or []) - set(new)
            if arrived:
                parts.append(f"arrived={sorted(arrived)}")
            if left:
                parts.append(f"left={sorted(left)}")
        else:
            parts.append(f"{key}: {old}→{new}")
    return ", ".join(parts)


def poll(
    interval_seconds: float = 10.0,
    duration_seconds: Optional[float] = 3600.0,
    domain: str = "vw",
) -> None:
    client = NextBikeClient()

    last_global_hash: Optional[str] = None
    last_place_hashes: dict[int, str] = {}
    last_place_data: dict[int, dict] = {}

    global_change_times: list[float] = []
    place_change_counts: defaultdict[int, int] = defaultdict(int)
    place_change_gaps: defaultdict[int, list[float]] = defaultdict(list)
    last_place_change_time: dict[int, float] = {}
    place_names: dict[int, str] = {}

    start = time.monotonic()
    poll_count = 0

    print(
        f"Polling /{domain} every {interval_seconds}s "
        f"for {duration_seconds or '∞'}s\n"
    )

    while True:
        elapsed = time.monotonic() - start
        if duration_seconds and elapsed >= duration_seconds:
            break

        try:
            [country] = client.maps.get_all(domains=[domain])
        except Exception as e:
            print(f"[{datetime.now().isoformat()}] fetch error: {e}")
            time.sleep(interval_seconds)
            continue

        now = time.monotonic()
        poll_count += 1

        # --- Global change detection ---
        gh = global_fingerprint(country)
        global_changed = last_global_hash is not None and gh != last_global_hash
        if global_changed:
            global_change_times.append(now)
            print(
                f"[{datetime.now().isoformat()}] GLOBAL CHANGE  "
                f"(#{len(global_change_times)})"
            )

        last_global_hash = gh

        # --- Per-place change detection ---
        for city in country.cities or []:
            for place in city.places or []:
                pid = place.uid
                place_names[pid] = place.name

                ph, pdata = place_fingerprint(place)
                prev_hash = last_place_hashes.get(pid)
                prev_data = last_place_data.get(pid, {})

                if prev_hash is not None and ph != prev_hash:
                    place_change_counts[pid] += 1
                    if pid in last_place_change_time:
                        place_change_gaps[pid].append(now - last_place_change_time[pid])
                    last_place_change_time[pid] = now

                    diff_str = format_diff(prev_data, pdata)
                    print(f"  ↳ place {pid:>10} '{place.name}'  {diff_str}")

                last_place_hashes[pid] = ph
                last_place_data[pid] = pdata

        time.sleep(interval_seconds)

    # --- Report ---
    total_time = time.monotonic() - start
    print("\n" + "=" * 60)
    print(f"RESULTS after {total_time:.0f}s ({poll_count} polls)")
    print("=" * 60)

    if len(global_change_times) >= 2:
        gaps = [b - a for a, b in zip(global_change_times, global_change_times[1:])]
        print(f"\nGlobal update rate:")
        print(f"  changes detected : {len(global_change_times)}")
        print(f"  mean gap         : {sum(gaps) / len(gaps):.1f}s")
        print(f"  min gap          : {min(gaps):.1f}s")
        print(f"  max gap          : {max(gaps):.1f}s")
    else:
        print(
            f"\nGlobal: only {len(global_change_times)} change(s) detected "
            f"— run longer for reliable stats."
        )

    if place_change_gaps:
        all_gaps = [g for gaps in place_change_gaps.values() for g in gaps]
        print(f"\nPer-place update rate (across all active places):")
        print(f"  mean gap         : {sum(all_gaps) / len(all_gaps):.1f}s")
        print(f"  min gap          : {min(all_gaps):.1f}s")
        print(f"  max gap          : {max(all_gaps):.1f}s")

        print(f"\nTop 10 most active places:")
        top = sorted(place_change_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        for pid, count in top:
            gaps = place_change_gaps[pid]
            mean_gap = sum(gaps) / len(gaps) if gaps else float("nan")
            name = place_names.get(pid, str(pid))
            print(
                f"  {pid:>10}  {name:<45}  changes={count:>4}  mean gap={mean_gap:>7.1f}s"
            )


if __name__ == "__main__":
    poll(
        interval_seconds=1.0,
        duration_seconds=60.0,
        domain="vw",
    )
