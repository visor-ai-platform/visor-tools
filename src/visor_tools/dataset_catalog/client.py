"""Async HTTP client for the cerevi-server registry & OME-Zarr gateway.

Configuration (env vars):
- VISOR_CATALOG_URL          base URL of cerevi-server (dev fallback: https://192.168.1.130:8080)
- VISOR_CATALOG_TLS_VERIFY   "true"/"false"; default "false" for dev / self-signed LAN
- VISOR_CATALOG_TIMEOUT_SEC  float seconds for HTTP timeout (default 10.0)
- VISOR_CATALOG_MAX_BYTES    int, hard cap on a single response body (default 1048576)

This client reads control-plane specimen JSON from `/registry/specimens` and
can construct cerevi-server-style OME-Zarr URLs. Chat visualization normally
overrides the public OME-Zarr base with visor-app's same-origin `/cerevi`
gateway so browsers do not depend on cerevi-server CORS headers.
"""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .models import DatasetKind, ImageMode, Specimen


# Dev-only fallback for the lab demo. Remote compose deployments require
# VISOR_CATALOG_URL explicitly so a cloud server cannot accidentally depend on
# the private LAN address.
DEFAULT_BASE_URL = "https://192.168.1.130:8080"
DEFAULT_TIMEOUT_SEC = 10.0
DEFAULT_MAX_BYTES = 1048576  # 1 MiB


class CatalogError(RuntimeError):
    """Raised when the catalog cannot be reached or returns invalid data."""


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off", ""}


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise CatalogError(f"{name} must be a float, got {raw!r}") from exc


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise CatalogError(f"{name} must be an int, got {raw!r}") from exc


def base_url() -> str:
    return os.environ.get("VISOR_CATALOG_URL", DEFAULT_BASE_URL).rstrip("/")


def tls_verify() -> bool:
    return _env_bool("VISOR_CATALOG_TLS_VERIFY", default=False)


def timeout_sec() -> float:
    return _env_float("VISOR_CATALOG_TIMEOUT_SEC", DEFAULT_TIMEOUT_SEC)


def max_bytes() -> int:
    return _env_int("VISOR_CATALOG_MAX_BYTES", DEFAULT_MAX_BYTES)


class CatalogClient:
    """Async client. Pass `transport=` for tests (httpx.MockTransport)."""

    def __init__(
        self,
        base: str | None = None,
        *,
        verify: bool | None = None,
        timeout: float | None = None,
        max_response_bytes: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base = (base or base_url()).rstrip("/")
        self._verify = tls_verify() if verify is None else verify
        self._timeout = timeout if timeout is not None else timeout_sec()
        self._max_bytes = max_response_bytes if max_response_bytes is not None else max_bytes()
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        kwargs: dict[str, Any] = {
            "base_url": self._base,
            "timeout": self._timeout,
            "verify": self._verify,
        }
        if self._transport is not None:
            kwargs["transport"] = self._transport
        return httpx.AsyncClient(**kwargs)

    async def _get_json(self, path: str) -> Any:
        async with self._client() as client:
            response = await client.get(path)
            response.raise_for_status()
            body = response.content
            if len(body) > self._max_bytes:
                raise CatalogError(
                    f"catalog response from {path} exceeds {self._max_bytes} bytes"
                )
            try:
                return json.loads(body)
            except json.JSONDecodeError as exc:
                raise CatalogError(f"catalog returned invalid JSON for {path}: {exc}") from exc

    async def list_specimens(self) -> list[Specimen]:
        data = await self._get_json("/registry/specimens")
        if not isinstance(data, list):
            raise CatalogError("/registry/specimens did not return a list")
        return [Specimen.model_validate(item) for item in data]

    async def get_specimen(self, specimen_id: str) -> Specimen:
        _validate_specimen_id(specimen_id)
        data = await self._get_json(f"/registry/specimens/{specimen_id}")
        if not isinstance(data, dict):
            raise CatalogError(f"/registry/specimens/{specimen_id} did not return an object")
        return Specimen.model_validate(data)

    def ome_zarr_url(
        self,
        specimen_id: str,
        kind: DatasetKind,
        variant: str,
        mode: ImageMode,
    ) -> str:
        """Mirror VISoRAPI.omeZarrUrl from cerevi-web."""
        _validate_specimen_id(specimen_id)
        _validate_variant(variant)
        return f"{self._base}/ome-zarr/{specimen_id}/{kind}/{variant}/{mode}"


# Path component validation — these become segments in URLs we hand to the
# browser, so reject anything that could escape or carry shell metacharacters.
_ID_BAD_CHARS = set("/\\?#&;|`$()<>\"' \t\n\r")


def _validate_specimen_id(value: str) -> None:
    if not isinstance(value, str) or not value:
        raise CatalogError("specimen_id must be a non-empty string")
    if any(ch in _ID_BAD_CHARS for ch in value):
        raise CatalogError(f"specimen_id contains forbidden character: {value!r}")
    if ".." in value:
        raise CatalogError("specimen_id may not contain '..'")


def _validate_variant(value: str) -> None:
    if not isinstance(value, str) or not value:
        raise CatalogError("variant must be a non-empty string")
    if any(ch in _ID_BAD_CHARS for ch in value):
        raise CatalogError(f"variant contains forbidden character: {value!r}")
    if ".." in value:
        raise CatalogError("variant may not contain '..'")
