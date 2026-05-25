import asyncio
import os
import pytest

from visor_tools.slurm.tools.submit import SubmitRequest, render_script, submit
from visor_tools.slurm.ssh_client import reset_client_for_tests


@pytest.fixture(autouse=True)
def _local_mode(monkeypatch):
    monkeypatch.setenv("VISOR_SLURM_MODE", "local")
    reset_client_for_tests()
    yield
    reset_client_for_tests()


def test_render_includes_array():
    req = SubmitRequest(
        dag_id="d1",
        skill_id="downsample_one_level",
        skill_module="m",
        tasklist_path="/tmp/t.json",
        n_tasks=5,
        array_concurrency=2,
        cpu="4",
        memory="16Gi",
    )
    script = render_script(req, job_name="visor-x-aaaa", log_dir="/tmp/logs")
    assert "#SBATCH --array=0-4%2" in script
    assert "#SBATCH --cpus-per-task=4" in script
    assert "--skill downsample_one_level" in script
    assert "--task-list /tmp/t.json" in script


def test_render_no_array_when_single_task():
    req = SubmitRequest(
        dag_id="d1",
        skill_id="validate_vsr",
        skill_module="m",
        tasklist_path="/tmp/t.json",
        n_tasks=1,
        array_concurrency=1,
    )
    script = render_script(req, job_name="visor-x", log_dir="/tmp/logs")
    assert "--array" not in script


@pytest.mark.asyncio
async def test_local_submit_runs_inline(tmp_path):
    tl = tmp_path / "t.json"
    tl.write_text("[]")
    # script will invoke `python -m visor_skills.runner ...` which is not installed
    # in this test env, so we redirect with a trivial command via VISOR_PYENV_ACTIVATE
    # actually simpler: monkeypatch the template? Instead, use a no-op skill_id and
    # accept that local submit will fail without visor_skills. Skip if not available.
    try:
        import visor_skills  # noqa: F401
    except ImportError:
        pytest.skip("visor_skills not installed in this env")

    req = SubmitRequest(
        dag_id="dtest",
        skill_id="validate_vsr",
        skill_module="visor_skills.atomic.validate_vsr.run",
        tasklist_path=str(tl),
        n_tasks=0,  # zero tasks → one iteration with index 0 but tasklist empty
        array_concurrency=1,
        log_dir=str(tmp_path / "out"),
        script_dir=str(tmp_path / "tmp"),
    )
    # n_tasks=0 → max(n_tasks,1)=1 iteration; runner with index 0 on empty list will fail.
    with pytest.raises(RuntimeError):
        await submit(req)
