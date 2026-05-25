"""Write VSR image metadata via visor-py (append-only execution_refs)."""
from __future__ import annotations

from copy import deepcopy
from typing import Any


def append_execution_ref(
    vsr_path: str,
    image_type: str,
    image_name: str,
    execution_ref: dict[str, Any],
) -> dict[str, Any]:
    import visor  # type: ignore

    img = visor.Image(vsr_path, image_type=image_type, image_name=image_name)
    attrs = deepcopy(dict(img.attrs))
    visor_attrs = attrs.setdefault("visor", {})
    refs = visor_attrs.setdefault("execution_refs", [])
    refs.append(execution_ref)
    img.update_attrs(attrs)
    return attrs


async def write_zarr_json(
    vsr_path: str,
    image_type: str,
    image_name: str,
    execution_ref: dict[str, Any],
) -> dict[str, Any]:
    return append_execution_ref(vsr_path, image_type, image_name, execution_ref)
