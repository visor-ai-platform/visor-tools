# visor-tools

MCP servers exposing infrastructure to `visor-exec` activities.

See `../DESIGN.md` §2, §4.4.

## Servers

- `slurm/` — SSH-based Slurm interface (sbatch / squeue / sacct / scancel) from K8s to login node.
- `storage/` — storage filesystem list/stat/read_small tools.
- `vsr_meta/` — VSR `zarr.json` metadata via `visor.py`.

Tools are control plane only. `storage.read_small` rejects files over 1 MB, and
VSR metadata tools never read array chunks.

## Critical constraint

No root on Slurm. SSH key mounted from K8s secret `slurm-ssh-key`.
