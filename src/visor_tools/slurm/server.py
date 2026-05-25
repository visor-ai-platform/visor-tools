"""[SPEC] Slurm MCP server entrypoint.

Transports: stdio (local dev) and SSE (K8s). Registers tools from
`visor_tools.slurm.tools.*`. Holds a single shared SSH client pool.
"""
from __future__ import annotations


def main() -> None:
    # TODO: build MCP server, attach submit / status / cancel / partitions tools.
    raise NotImplementedError("slurm.server.main")


if __name__ == "__main__":
    main()
