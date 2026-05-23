from typing import List, Optional

from auth import QueryParamAuth
from base_endpoint import BaseModule
from modules.bike_types.models import BikeType
from utils import check_response


class BikeTypes(BaseModule):
    base_url = "https://api2.nextbike.net/api/v1.1"

    def get_all(self) -> List[BikeType]:
        endpoint = "/getBikeTypes.json"
        response = self._get(endpoint)

        check_response(response)

        data = response.json().get("items", [])
        return [BikeType(**item) for item in data]
