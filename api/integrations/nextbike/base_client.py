import requests

from .base_endpoint import BaseModule


class BaseClient:
    """
    A thin facade that groups endpoints and shares an HTTP session.
    """

    def __init__(self):
        self._session = requests.Session()

    def _register(self, endpoint: BaseModule) -> BaseModule:
        """Inject the shared session into an endpoint."""
        endpoint._session = self._session
        return endpoint
