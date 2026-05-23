from typing import List, Optional

from base_endpoint import BaseEndpoint
from models import Country


class Maps(BaseEndpoint):
    def get_all(
        self,
        city: Optional[str] = None,
        domains: Optional[str] = None,
        countries: Optional[str] = None,
        place: Optional[int] = None,
        station: Optional[int] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        limit: Optional[int] = None,
        distance: Optional[int] = None,
        bike_distance: Optional[int] = None,
    ) -> List[Country]:
        """
        Get Nextbike live map data with optional filters.

        Args:
            city (Optional[str]):
                Comma-separated list of Nextbike city UIDs.

            domains (Optional[str]):
                Comma-separated list of Nextbike domain codes.

            countries (Optional[str]):
                Comma-separated list of ISO 3166-1 alpha-2 country codes.

            place (Optional[int]):
                Nextbike place UID.

            station (Optional[int]):
                Nextbike station number.

            lat (Optional[float]):
                Latitude of center point.

            lng (Optional[float]):
                Longitude of center point.

            limit (Optional[int]):
                Maximum number of returned stations within radius.
                Only valid when `lat` and `lng` are provided.

            distance (Optional[int]):
                Radius filter in meters.
                Only considered when `lat` and `lng` are provided.

            bike_distance (Optional[int]):
                Radius limit in meters around (`lat`, `lng`)
                for returned free-floating bikes.

        Returns:
            List[Country]:
                Parsed list of country objects.
        """
        endpoint = "/maps/nextbike-live.json"

        params = {
            "city": city,
            "domains": domains,
            "countries": countries,
            "place": place,
            "station": station,
            "lat": lat,
            "lng": lng,
            "limit": limit,
            "distance": distance,
            "bike_distance": bike_distance,
        }

        # Remove unset parameters
        params = {k: v for k, v in params.items() if v is not None}

        response = self._get(endpoint, params=params)

        check_response(response)

        data = response.json().get("countries", [])
        return [Country(**item) for item in data]


def check_response(response):
    content_type = response.headers.get("content-type")
    if content_type not in ["application/json", "application/json; charset=utf-8"]:
        raise ValueError("Unexpected response format, expected JSON.")
