"""scancel via SSH (no-op in local mode)."""
from __future__ import annotations

import asyncio

from ..ssh_client import get_client


async def cancel(job_id: str) -> None:
    if job_id.startswith("local-"):
        return
    await get_client().run(f"scancel {job_id}", check=False)


def cancel_sync(job_id: str) -> None:
    asyncio.run(cancel(job_id))
