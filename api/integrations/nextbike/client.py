from auth import NoAuth
from base_client import BaseClient
from endpoints import Maps


class NextBikeClient(BaseClient):
    maps: Maps

    def __init__(self, base_url: str | None = None):
        self._base_url = base_url or "https://maps.nextbike.net"
        self.maps = Maps(self)

        super().__init__(
            self._base_url,
            auth_strategy=NoAuth(),
        )


if __name__ == "__main__":
    client = NextBikeClient()
    print(client.maps.get_all(station=9501))
