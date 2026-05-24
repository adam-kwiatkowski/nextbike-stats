from .auth import QueryParamAuth
from .base_client import BaseClient
from .modules.bike_types.endpoints import BikeTypes
from .modules.maps.endpoints import Maps


class NextBikeClient(BaseClient):
    maps: Maps
    bike_types: BikeTypes

    def __init__(self, api_key: str):
        super().__init__()
        self.maps = self._register(Maps())
        self.bike_types = self._register(
            BikeTypes(auth_strategy=QueryParamAuth(token=api_key, param_name="api_key"))
        )


if __name__ == "__main__":
    client = NextBikeClient("")
    print(client.maps.get_all(domains=["vw"]))
    print(client.bike_types.get_all()[:10])
