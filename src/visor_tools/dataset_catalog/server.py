"""MCP server exposing dataset_catalog tools over streamable HTTP.

Wraps the async catalog functions in `visor_tools.dataset_catalog.tools` as
MCP tools so the agent can consume them via the MCP protocol instead of an
in-process Python import. Run as an ASGI app:

    uvicorn visor_tools.dataset_catalog.server:app --host 0.0.0.0 --port 8000

The endpoint is mounted at the FastMCP default (`/mcp`).
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from .client import CatalogClient
from .tools import get_specimen as _get_specimen
from .tools import list_specimens as _list_specimens
from .tools import search_specimens as _search_specimens


mcp = FastMCP(
    "visor-tools-dataset-catalog",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "127.0.0.1:*",
            "localhost:*",
            "visor-tools:*",
            "visor-agent:*",
        ],
        allowed_origins=[
            "http://127.0.0.1:*",
            "http://localhost:*",
            "http://visor-tools:*",
            "http://visor-agent:*",
        ],
    ),
)


@mcp.tool()
async def list_specimens() -> list[dict[str, Any]]:
    """Return every specimen in the cerevi-server registry."""
    specimens = await _list_specimens(CatalogClient())
    return [sp.model_dump(by_alias=True, exclude_none=True) for sp in specimens]


@mcp.tool()
async def get_specimen(specimen_id: str) -> dict[str, Any]:
    """Return a single specimen record by id."""
    specimen = await _get_specimen(specimen_id, CatalogClient())
    return specimen.model_dump(by_alias=True, exclude_none=True)


@mcp.tool()
async def search_specimens(
    query: str,
    species: str | None = None,
    max_results: int = 5,
) -> list[dict[str, Any]]:
    """Return top-N specimen candidates ranked by keyword score."""
    candidates = await _search_specimens(
        query,
        species=species,
        max_results=max_results,
        client=CatalogClient(),
    )
    return [c.model_dump(exclude_none=True) for c in candidates]


app = mcp.streamable_http_app()


def main() -> None:
    """Stdio entrypoint, used by `python -m visor_tools.dataset_catalog.server`."""
    mcp.run()


if __name__ == "__main__":
    main()
