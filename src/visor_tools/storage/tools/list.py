"""List entries under a storage directory (path-gated)."""
from __future__ import annotations

import os

from .._guard import _check


def list_entries(path: str) -> list[dict]:
    _check(path)
    out = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        st = os.stat(full)
        out.append({"name": name, "is_dir": os.path.isdir(full), "size": st.st_size})
    return out


async def ls(path: str) -> list[dict]:
    return list_entries(path)
