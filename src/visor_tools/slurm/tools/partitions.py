"""Read Slurm partition capacity (idle/total CPUs) via sinfo.

In `local` mode we report a synthetic capacity based on the local CPU count
so the sizer can still produce a reasonable concurrency cap.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass

from ..ssh_client import get_client


@dataclass
class PartitionCapacity:
    partition: str
    idle_cpus: int
    total_cpus: int
    state: str = "up"


async def capacity(partition: str = "cpu") -> PartitionCapacity:
    client = get_client()
    if client.config.mode == "local":
        n = os.cpu_count() or 4
        return PartitionCapacity(partition=partition, idle_cpus=n, total_cpus=n)

    # %C = "A/I/O/T" allocated/idle/other/total
    rc, out, _ = await client.run(
        f"sinfo -h -p {partition} -o '%C %a' --noconvert", check=False
    )
    if rc != 0 or not out.strip():
        return PartitionCapacity(partition=partition, idle_cpus=0, total_cpus=0, state="down")
    line = out.strip().splitlines()[0]
    fields = line.split()
    cpus_field = fields[0]
    state = fields[1] if len(fields) > 1 else "up"
    try:
        _alloc, idle, _other, total = (int(x) for x in cpus_field.split("/"))
    except ValueError:
        idle, total = 0, 0
    return PartitionCapacity(
        partition=partition, idle_cpus=idle, total_cpus=total, state=state
    )


def capacity_sync(partition: str = "cpu") -> PartitionCapacity:
    return asyncio.run(capacity(partition))


async def partitions(partition: str = "cpu") -> PartitionCapacity:
    return await capacity(partition)


def partitions_sync(partition: str = "cpu") -> PartitionCapacity:
    return asyncio.run(partitions(partition))
