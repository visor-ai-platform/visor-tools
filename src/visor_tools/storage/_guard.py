"""Storage filesystem tools. All paths gated to `VISOR_STORAGE_PREFIX`."""
from __future__ import annotations

import os
import re
from pathlib import PurePosixPath

_SHELL_META_RE = re.compile(r"[;|&`$]|\$\(|&&|\|\|")


def _prefix() -> str:
    return os.environ.get("VISOR_STORAGE_PREFIX", "/visor/").rstrip("/") + "/"


def _check(path: str) -> None:
    if not isinstance(path, str) or not path:
        raise ValueError("path must be a non-empty string")
    if _SHELL_META_RE.search(path):
        raise ValueError("path contains shell metacharacter")
    if not path.startswith("/"):
        raise ValueError("path must be absolute")
    if ".." in PurePosixPath(path).parts:
        raise ValueError("'..' segment not allowed")
    if not (path + "/").startswith(_prefix()):
        raise ValueError(f"path must be under storage prefix {_prefix()}")
