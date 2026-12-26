"""Client for the Sprites connector gateway.

The gateway identifies the calling Sprite and attaches the stored credential, so no key
ever exists here. Docs: https://docs.fly.io/sprites/sprites-2/connectors.md
"""
import asyncio
import time

import httpx

from .. import log

BASE = "http://sprite.internal/v1/gateway"


class ConnectorError(Exception):
    """kind: unavailable | restricted | rate_limited | upstream | rejected"""

    def __init__(self, kind: str, message: str, status: int | None = None, retry_after: float | None = None,
                 body=None):
        super().__init__(message)
        self.kind, self.status, self.retry_after, self.body = kind, status, retry_after, body

    @property
    def retryable(self) -> bool:
        return self.kind in ("rate_limited", "upstream")


class Gateway:
    def __init__(self, client: httpx.AsyncClient | None = None, base: str = BASE):
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(60, connect=10))
        self.base = base
        self._listing: tuple[float, dict] | None = None

    async def listing(self, refresh: bool = False) -> dict:
        if not refresh and self._listing and time.monotonic() - self._listing[0] < 120:
            return self._listing[1]
        try:
            response = await self.client.get(f"{self.base}/list", timeout=15)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ConnectorError("unavailable", f"The Sprites connector gateway is not reachable ({type(exc).__name__}).")
        self._listing = (time.monotonic(), data)
        return data

    async def find(self, match: dict, refresh: bool = False) -> dict:
        data = await self.listing(refresh)

        def matches(item):
            return item.get("provider") == match["provider"] and (
                "host" not in match or item.get("upstream_host") == match["host"])

        for item in data.get("connections", []):
            if matches(item):
                return item
        if any(matches(item) for item in data.get("restricted", [])):
            raise ConnectorError("restricted", "This connector's access policy does not include this Sprite.")
        raise ConnectorError("unavailable", "This connector is not set up in the Fly.io dashboard.")

    async def request(self, match: dict, method: str, path: str, *, retries: int = 0, **kwargs) -> httpx.Response:
        """`retries` must stay 0 for writes that are not idempotent."""
        connection = await self.find(match)
        for attempt in range(retries + 1):
            started = time.monotonic()
            try:
                response = await self.client.request(method, connection["gateway_base_url"] + path, **kwargs)
            except httpx.HTTPError as exc:
                error = ConnectorError("upstream", f"{match['provider']}: {type(exc).__name__}")
            else:
                log.info("connector_call", provider=match["provider"], method=method, path=path.split("?")[0],
                         status=response.status_code, ms=int((time.monotonic() - started) * 1000))
                if response.is_success:
                    return response
                error = self._error(match, response)
            if attempt == retries or error.kind != "upstream":
                raise error
            await asyncio.sleep(1.5 * (attempt + 1))
        raise AssertionError("unreachable")

    @staticmethod
    def _error(match: dict, response: httpx.Response) -> ConnectorError:
        try:
            body = response.json()
        except ValueError:
            body = response.text[:500]
        detail = body.get("error", body.get("message", body)) if isinstance(body, dict) else body
        if isinstance(detail, dict):
            detail = detail.get("message", detail)
        status = response.status_code
        kind = "rate_limited" if status == 429 else "upstream" if status >= 500 else "rejected"
        try:
            retry_after = float(response.headers.get("retry-after", ""))
        except ValueError:
            retry_after = None
        return ConnectorError(kind, f"{match['provider']} returned {status}: {str(detail)[:300]}",
                              status, retry_after, body)
