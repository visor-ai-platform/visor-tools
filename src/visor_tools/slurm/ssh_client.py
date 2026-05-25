"""SSH client to Slurm login node, with a `local` mode for dev/CI.

Two modes selected via env `VISOR_SLURM_MODE`:
- `ssh` (default): asyncssh to `VISOR_SLURM_HOST` as `VISOR_SLURM_USER` with
  key at `VISOR_SLURM_KEY_PATH` (default `/etc/visor/slurm/id_ed25519`).
- `local`: every `run(cmd)` shells out via `asyncio.create_subprocess_shell`
  on the same host. Used by docker-compose / pytest.
"""
from __future__ import annotations

import asyncio
import os
import shlex
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SlurmSSHConfig:
    mode: str  # "ssh" | "local"
    host: Optional[str] = None
    user: Optional[str] = None
    key_path: Optional[str] = None

    @classmethod
    def from_env(cls) -> "SlurmSSHConfig":
        mode = os.environ.get("VISOR_SLURM_MODE", "ssh").lower()
        if mode == "local":
            return cls(mode="local")
        return cls(
            mode="ssh",
            host=os.environ["VISOR_SLURM_HOST"],
            user=os.environ["VISOR_SLURM_USER"],
            key_path=os.environ.get(
                "VISOR_SLURM_KEY_PATH", "/etc/visor/slurm/id_ed25519"
            ),
        )


class SlurmSSHClient:
    """asyncssh-backed client with `local` fallback. Single instance per process."""

    def __init__(self, config: SlurmSSHConfig) -> None:
        self.config = config
        self._conn = None  # type: ignore[assignment]
        self._lock = asyncio.Lock()

    async def _connect(self):
        if self.config.mode == "local":
            return None
        import asyncssh
        return await asyncssh.connect(
            host=self.config.host,
            username=self.config.user,
            client_keys=[self.config.key_path] if self.config.key_path else None,
            known_hosts=None,
        )

    async def _ensure(self):
        if self.config.mode == "local":
            return
        if self._conn is None:
            async with self._lock:
                if self._conn is None:
                    self._conn = await self._connect()

    async def run(self, cmd: str, *, check: bool = False) -> tuple[int, str, str]:
        await self._ensure()
        if self.config.mode == "local":
            proc = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            rc = proc.returncode or 0
            out = stdout.decode("utf-8", "replace")
            err = stderr.decode("utf-8", "replace")
        else:
            result = await self._conn.run(cmd, check=False)  # type: ignore[union-attr]
            rc = int(result.exit_status or 0)
            out = result.stdout or ""
            err = result.stderr or ""
        if check and rc != 0:
            raise RuntimeError(
                f"command failed (rc={rc}): {cmd}\nstdout: {out}\nstderr: {err}"
            )
        return rc, out, err

    async def write_file(self, path: str, content: str, *, mode: int = 0o755) -> None:
        await self._ensure()
        if self.config.mode == "local":
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(content)
            os.chmod(path, mode)
            return
        async with self._conn.start_sftp_client() as sftp:  # type: ignore[union-attr]
            async with sftp.open(path, "w") as f:
                await f.write(content)
            await sftp.chmod(path, mode)

    async def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            await self._conn.wait_closed()
            self._conn = None


_client: SlurmSSHClient | None = None


def get_client() -> SlurmSSHClient:
    global _client
    if _client is None:
        _client = SlurmSSHClient(SlurmSSHConfig.from_env())
    return _client


def reset_client_for_tests() -> None:
    global _client
    _client = None


def quote(arg: str) -> str:
    return shlex.quote(arg)
