"""Return small filesystem metadata for a path under shared storage."""
from __future__ import annotations

import os

from .._guard import _check


def stat_path(path: str) -> dict[str, object]:
    _check(path)
    info = os.stat(path)
    return {
        "path": path,
        "is_dir": os.path.isdir(path),
        "size": info.st_size,
        "mtime": info.st_mtime,
    }


async def stat(path: str) -> dict[str, object]:
    return stat_path(path)