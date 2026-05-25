"""Read a small text file from shared storage with a hard size guard."""
from __future__ import annotations

import os

from .._guard import _check


MAX_BYTES = 1_000_000


def read_text(path: str) -> str:
    _check(path)
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise ValueError(f"refusing to read {size} bytes; limit is {MAX_BYTES}")
    with open(path) as f:
        return f.read()


async def read(path: str) -> str:
    return read_text(path)


async def read_small(path: str) -> str:
    return read_text(path)
