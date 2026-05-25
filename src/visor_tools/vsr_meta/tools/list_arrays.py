"""List array metadata locations in a VSR store without reading chunks."""
from __future__ import annotations

import json
import os

from visor_tools.storage._guard import _check


def _is_array_metadata(path: str) -> bool:
    try:
        with open(path) as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return False
    return "shape" in data and "data_type" in data


def list_array_metadata(vsr_path: str) -> list[dict[str, object]]:
    _check(vsr_path)
    arrays: list[dict[str, object]] = []
    for root, _dirs, files in os.walk(vsr_path):
        if "zarr.json" not in files:
            continue
        metadata_path = os.path.join(root, "zarr.json")
        if not _is_array_metadata(metadata_path):
            continue
        rel_path = os.path.relpath(root, vsr_path)
        arrays.append({"path": "." if rel_path == "." else rel_path})
    return sorted(arrays, key=lambda item: str(item["path"]))


async def list_arrays(vsr_path: str) -> list[dict[str, object]]:
    return list_array_metadata(vsr_path)