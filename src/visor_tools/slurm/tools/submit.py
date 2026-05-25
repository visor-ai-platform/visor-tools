"""Idempotent sbatch via SSH (or local subprocess).

A submission is uniquely identified by `idempotency_key` (typically
`sha256(dag_id || skill_id || stage_index)`). The Slurm job name is set
to this key prefix so a re-submission can detect an existing job via
`sacct -X --name=<key> --format=JobID -n -P`.

In `local` mode (no Slurm), the job script is executed inline as a single
foreground process for each array index. Used for dev/CI.
"""
from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..ssh_client import SlurmSSHClient, get_client


_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(
    loader=FileSystemLoader(_TEMPLATE_DIR),
    autoescape=select_autoescape(disabled_extensions=(".j2",)),
    keep_trailing_newline=True,
)


@dataclass
class SubmitRequest:
    dag_id: str
    skill_id: str
    skill_module: str  # informational; runner finds module via registry
    tasklist_path: str
    n_tasks: int
    array_concurrency: int
    cpu: str = "2"
    memory: str = "4Gi"
    time_limit: str = "1-00:00:00"
    partition: str = "cpu"
    log_dir: str = "/visor/outputs"
    script_dir: str = "/visor/temp"
    extra_sbatch: str = ""
    idempotency_key: str = ""


@dataclass
class SubmitResult:
    job_id: str
    reused: bool
    script_path: str


def render_script(req: SubmitRequest, job_name: str, log_dir: str) -> str:
    template = _env.get_template("slurm_job.sh.j2")
    array_spec = (
        f"0-{req.n_tasks - 1}%{req.array_concurrency}" if req.n_tasks > 1 else None
    )
    return template.render(
        job_name=job_name,
        skill_id=req.skill_id,
        tasklist_path=req.tasklist_path,
        log_dir=log_dir,
        partition=req.partition,
        cpu=req.cpu,
        memory=req.memory,
        time_limit=req.time_limit,
        array_spec=array_spec,
        extra_sbatch=req.extra_sbatch,
    )


async def _probe_existing(client: SlurmSSHClient, job_name: str) -> Optional[str]:
    if client.config.mode == "local":
        return None
    rc, out, _ = await client.run(
        f"sacct -X --name={job_name} --format=JobID -n -P --starttime=now-7days",
        check=False,
    )
    if rc != 0:
        return None
    for line in out.splitlines():
        jid = line.strip()
        if jid and not jid.endswith(".batch"):
            return jid
    return None


_JOBID_RE = re.compile(r"Submitted batch job (\d+)")


async def submit(req: SubmitRequest) -> SubmitResult:
    client = get_client()
    short = req.skill_id.split(".")[-1]
    key = req.idempotency_key[:12] if req.idempotency_key else req.dag_id[:8]
    job_name = f"visor-{short}-{key}"

    existing = await _probe_existing(client, job_name)
    if existing:
        return SubmitResult(job_id=existing, reused=True, script_path="")

    script_dir = f"{req.script_dir}/{req.dag_id}/scripts"
    log_dir = f"{req.log_dir}/{req.dag_id}/.visor/logs"
    if client.config.mode == "local":
        os.makedirs(script_dir, exist_ok=True)
        os.makedirs(log_dir, exist_ok=True)
    else:
        await client.run(f"mkdir -p {script_dir} {log_dir}", check=True)
    script_path = f"{script_dir}/{req.skill_id}.sh"
    script = render_script(req, job_name=job_name, log_dir=log_dir)
    await client.write_file(script_path, script, mode=0o755)

    if client.config.mode == "local":
        for idx in range(max(req.n_tasks, 1)):
            cmd = f"SLURM_ARRAY_TASK_ID={idx} bash {script_path}"
            rc, out, err = await client.run(cmd, check=False)
            log_base = f"{log_dir}/{req.skill_id}_local_{idx}"
            with open(f"{log_base}.out", "w") as f:
                f.write(out)
            with open(f"{log_base}.err", "w") as f:
                f.write(err)
            if rc != 0:
                raise RuntimeError(
                    f"local task {idx} failed (rc={rc}). See {log_base}.err"
                )
        return SubmitResult(
            job_id=f"local-{job_name}",
            reused=False,
            script_path=script_path,
        )

    rc, out, err = await client.run(f"sbatch {script_path}", check=True)
    m = _JOBID_RE.search(out)
    if not m:
        raise RuntimeError(f"could not parse sbatch output: {out!r} stderr={err!r}")
    return SubmitResult(job_id=m.group(1), reused=False, script_path=script_path)


def submit_sync(req: SubmitRequest) -> SubmitResult:
    return asyncio.run(submit(req))
