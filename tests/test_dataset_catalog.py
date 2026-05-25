"""Tests for visor_tools.dataset_catalog (httpx MockTransport, no network)."""
from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from visor_tools.dataset_catalog.client import CatalogClient, CatalogError
from visor_tools.dataset_catalog.tools import (
    get_specimen,
    list_specimens,
    score_specimen,
    search_specimens,
)


SPECIMENS_FIXTURE: list[dict[str, Any]] = [
    {
        "id": "RM009",
        "kind": "specimen",
        "name": "Mouse brain RM009",
        "species": "Mus musculus",
        "description": "Adult mouse whole brain, light-sheet recon.",
        "imageVariants": ["recon-v2"],
        "regionMaskVariants": [],
        "meshVariants": ["v1"],
    },
    {
        "id": "ZF003",
        "kind": "specimen",
        "name": "Zebrafish larva ZF003",
        "species": "Danio rerio",
        "description": "5 dpf larva, confocal.",
        "imageVariants": ["recon-v1"],
    },
    {
        "id": "ATLAS_CCFv3",
        "kind": "atlas",
        "name": "Allen CCFv3",
        "species": "Mus musculus",
        "description": "Reference atlas.",
    },
]


def _make_client(handler) -> CatalogClient:
    transport = httpx.MockTransport(handler)
    return CatalogClient(base="http://catalog.test", verify=True, transport=transport)


def _ok_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/registry/specimens":
        return httpx.Response(200, content=json.dumps(SPECIMENS_FIXTURE).encode())
    if request.url.path.startswith("/registry/specimens/"):
        sid = request.url.path.rsplit("/", 1)[-1]
        match = next((s for s in SPECIMENS_FIXTURE if s["id"] == sid), None)
        if match is None:
            return httpx.Response(404, content=b'{"detail":"not found"}')
        return httpx.Response(200, content=json.dumps(match).encode())
    return httpx.Response(404)


@pytest.mark.asyncio
async def test_list_specimens_parses_fixture() -> None:
    client = _make_client(_ok_handler)
    specimens = await list_specimens(client)
    assert [s.id for s in specimens] == ["RM009", "ZF003", "ATLAS_CCFv3"]
    assert specimens[0].image_variants == ["recon-v2"]
    assert specimens[0].mesh_variants == ["v1"]


@pytest.mark.asyncio
async def test_get_specimen_returns_match() -> None:
    client = _make_client(_ok_handler)
    sp = await get_specimen("RM009", client)
    assert sp.name == "Mouse brain RM009"
    assert sp.species == "Mus musculus"


@pytest.mark.asyncio
async def test_get_specimen_404_raises() -> None:
    client = _make_client(_ok_handler)
    with pytest.raises(httpx.HTTPStatusError):
        await get_specimen("nope", client)


@pytest.mark.asyncio
async def test_search_ranks_by_keyword() -> None:
    client = _make_client(_ok_handler)
    results = await search_specimens("mouse brain", client=client)
    assert results
    assert results[0].id == "RM009"
    assert results[0].score and results[0].score > 0


@pytest.mark.asyncio
async def test_search_filters_by_species() -> None:
    client = _make_client(_ok_handler)
    results = await search_specimens("brain", species="Danio rerio", client=client)
    assert all(r.species == "Danio rerio" for r in results)


@pytest.mark.asyncio
async def test_search_blank_query_returns_all_capped() -> None:
    client = _make_client(_ok_handler)
    results = await search_specimens("", max_results=2, client=client)
    assert len(results) == 2


def test_score_specimen_zero_for_no_match() -> None:
    from visor_tools.dataset_catalog.models import Specimen

    sp = Specimen(id="X", name="X", species="Cat")
    assert score_specimen(sp, "mouse") == (0.0, "")


@pytest.mark.asyncio
async def test_response_too_large_rejected() -> None:
    big = b"x" * 200_000

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=big)

    transport = httpx.MockTransport(handler)
    client = CatalogClient(
        base="http://catalog.test",
        verify=True,
        max_response_bytes=1024,
        transport=transport,
    )
    with pytest.raises(CatalogError, match="exceeds"):
        await client.list_specimens()


@pytest.mark.asyncio
async def test_invalid_json_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json")

    client = _make_client(handler)
    with pytest.raises(CatalogError, match="invalid JSON"):
        await client.list_specimens()


def test_ome_zarr_url_construction() -> None:
    client = CatalogClient(base="http://catalog.test")
    url = client.ome_zarr_url("RM009", "image", "recon-v2", "yz")
    assert url == "http://catalog.test/ome-zarr/RM009/image/recon-v2/yz"


def test_ome_zarr_url_rejects_traversal() -> None:
    client = CatalogClient(base="http://catalog.test")
    with pytest.raises(CatalogError):
        client.ome_zarr_url("../etc", "image", "v1", "3d")
    with pytest.raises(CatalogError):
        client.ome_zarr_url("RM009", "image", "v1;rm", "3d")


def test_tls_verify_env(monkeypatch: pytest.MonkeyPatch) -> None:
    from visor_tools.dataset_catalog.client import tls_verify

    monkeypatch.delenv("VISOR_CATALOG_TLS_VERIFY", raising=False)
    assert tls_verify() is False  # dev default
    monkeypatch.setenv("VISOR_CATALOG_TLS_VERIFY", "true")
    assert tls_verify() is True
    monkeypatch.setenv("VISOR_CATALOG_TLS_VERIFY", "0")
    assert tls_verify() is False
