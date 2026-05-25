"""Query Slurm job state via squeue + sacct.

In `local` mode, jobs are run synchronously by `submit()`, so a `local-`
prefixed job_id always reports COMPLETED.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass

from ..ssh_client import get_client


TERMINAL_STATES = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "NODE_FAIL"}

_MAP = {
    "PENDING": "PENDING", "PD": "PENDING",
    "CONFIGURING": "PENDING", "CF": "PENDING",
    "RUNNING": "RUNNING", "R": "RUNNING",
    "COMPLETING": "RUNNING", "CG": "RUNNING",
    "COMPLETED": "COMPLETED", "CD": "COMPLETED",
    "FAILED": "FAILED", "F": "FAILED",
    "CANCELLED": "CANCELLED", "CA": "CANCELLED",
    "TIMEOUT": "TIMEOUT", "TO": "TIMEOUT",
    "NODE_FAIL": "NODE_FAIL", "NF": "NODE_FAIL",
    "OUT_OF_MEMORY": "FAILED", "OOM": "FAILED",
    "PREEMPTED": "FAILED", "PR": "FAILED",
    "BOOT_FAIL": "FAILED", "BF": "FAILED",
    "DEADLINE": "FAILED", "DL": "FAILED",
}


def map_state(raw: str) -> str:
    base = raw.split()[0].split("+")[0] if raw else ""
    return _MAP.get(base, "UNKNOWN")


@dataclass
class JobStatus:
    job_id: str
    state: str
    raw_state: str = ""
    exit_code: str = ""
    elapsed: str = ""


async def status(job_id: str) -> JobStatus:
    if job_id.startswith("local-"):
        return JobStatus(job_id=job_id, state="COMPLETED", raw_state="COMPLETED")

    client = get_client()
    rc, out, _ = await client.run(f"squeue -h -j {job_id} -o '%T'", check=False)
    if rc == 0 and out.strip():
        raw = out.strip().splitlines()[0]
        return JobStatus(job_id=job_id, state=map_state(raw), raw_state=raw)

    rc, out, _ = await client.run(
        f"sacct -j {job_id} -X -n -P -o JobID,State,ExitCode,Elapsed",
        check=False,
    )
    if rc != 0 or not out.strip():
        return JobStatus(job_id=job_id, state="UNKNOWN")
    parts = out.strip().splitlines()[0].split("|")
    if len(parts) < 4:
        return JobStatus(job_id=job_id, state="UNKNOWN", raw_state=out)
    _, raw, exit_code, elapsed = parts[:4]
    return JobStatus(
        job_id=job_id,
        state=map_state(raw),
        raw_state=raw,
        exit_code=exit_code,
        elapsed=elapsed,
    )


def status_sync(job_id: str) -> JobStatus:
    return asyncio.run(status(job_id))
