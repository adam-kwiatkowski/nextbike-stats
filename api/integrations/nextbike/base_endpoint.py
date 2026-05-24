import logging
from typing import Optional

import requests

from .auth import AuthStrategy, NoAuth

logger = logging.getLogger(__name__)


class BaseModule:
    """
    A base class for interacting with API endpoints.

    Each subclass declares its own ``base_url``, ``auth_strategy``, and
    ``default_headers`` as class-level attributes.  All three can be
    overridden per-instance via ``__init__`` keyword arguments.
    """

    base_url: str
    auth_strategy: AuthStrategy = NoAuth()
    default_headers: dict = {"Accept": "application/json"}

    def __init__(
        self,
        *,
        base_url: Optional[str] = None,
        auth_strategy: Optional[AuthStrategy] = None,
        headers: Optional[dict] = None,
        session: Optional[requests.Session] = None,
    ):
        if base_url is not None:
            self.base_url = base_url
        if auth_strategy is not None:
            self.auth_strategy = auth_strategy
        if headers is not None:
            self.default_headers = {**self.default_headers, **headers}

        self._session = session or requests.Session()

    def _make_request(
        self,
        method: str,
        path: str,
        headers: dict | None = None,
        auth: bool = True,
        **kwargs,
    ):
        """
        Handles HTTP requests.
        """
        url = f"{self.base_url}{path}"

        request_headers = {**self.default_headers, **(headers or {})}

        req = requests.Request(method, url, headers=request_headers, **kwargs)
        prepared_request = self._session.prepare_request(req)

        if auth:
            self.auth_strategy.apply(prepared_request)

        logger.debug(
            f"Making a {method.upper()} request to {prepared_request.url}"
            f"\n\tHeaders: {prepared_request.headers}"
            f"\n\tData: {kwargs}"
        )

        response = self._session.send(prepared_request)
        response.raise_for_status()
        return response

    def _get(self, path, params: dict = None, auth: bool = True):
        """
        Makes a GET request.
        """
        return self._make_request("get", path, params=params, auth=auth)

    def _post(self, path, params: dict = None, auth: bool = True):
        """
        Makes a POST request.
        """
        return self._make_request("post", path, params=params, auth=auth)
