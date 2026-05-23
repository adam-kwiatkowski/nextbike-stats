from base_client import BaseClient
from modules.maps.endpoints import Maps


class NextBikeClient(BaseClient):
    maps: Maps

    def __init__(self):
        super().__init__()
        self.maps = self._register(Maps())
        


if __name__ == "__main__":
    client = NextBikeClient()
    print(client.maps.get_all(domains=["vw"]))
