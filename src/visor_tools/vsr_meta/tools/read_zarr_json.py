"""Read VSR zarr.json metadata without array chunk access."""
from __future__ import annotations

import json
import os
from typing import Any

from visor_tools.storage._guard import _check


MAX_METADATA_BYTES = 1_000_000


def _read_json(path: str) -> dict[str, Any]:
    size = os.path.getsize(path)
    if size > MAX_METADATA_BYTES:
        raise ValueError(f"refusing to read {size} bytes; limit is {MAX_METADATA_BYTES}")
    with open(path) as handle:
        return json.load(handle)


def read_metadata(vsr_path: str) -> dict[str, Any]:
    _check(vsr_path)
    metadata_path = os.path.join(vsr_path, "zarr.json")
    data = _read_json(metadata_path)
    attributes = data.get("attributes", {}) if isinstance(data, dict) else {}
    ome = attributes.get("ome", {}) if isinstance(attributes, dict) else {}
    multiscales = ome.get("multiscales", []) if isinstance(ome, dict) else []
    datasets = multiscales[0].get("datasets", []) if multiscales else []
    return {
        "path": vsr_path,
        "shape": data.get("shape"),
        "dtype": data.get("data_type") or data.get("dtype"),
        "axes": data.get("axes") or (multiscales[0].get("axes") if multiscales else None),
        "resolutions": [item.get("path") for item in datasets if isinstance(item, dict)],
        "zarr_json": data,
    }


def get_image_attrs(vsr_path: str, image_type: str, image_name: str) -> dict[str, Any]:
    import visor  # type: ignore
    img = visor.Image(vsr_path, image_type=image_type, image_name=image_name)
    return dict(img.attrs)


async def get_attrs(vsr_path: str, image_type: str, image_name: str) -> dict[str, Any]:
    return get_image_attrs(vsr_path, image_type, image_name)


async def info(vsr_path: str) -> dict[str, Any]:
    return read_metadata(vsr_path)


async def read_zarr_json(vsr_path: str) -> dict[str, Any]:
    return read_metadata(vsr_path)
