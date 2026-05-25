import os
import pytest

from visor_tools.slurm.ssh_client import SlurmSSHConfig, SlurmSSHClient, reset_client_for_tests


@pytest.fixture(autouse=True)
def _local_mode(monkeypatch):
    monkeypatch.setenv("VISOR_SLURM_MODE", "local")
    reset_client_for_tests()
    yield
    reset_client_for_tests()


@pytest.mark.asyncio
async def test_local_run_echo():
    cli = SlurmSSHClient(SlurmSSHConfig.from_env())
    rc, out, err = await cli.run("echo hello")
    assert rc == 0
    assert out.strip() == "hello"
    assert err == ""


@pytest.mark.asyncio
async def test_local_run_check_raises():
    cli = SlurmSSHClient(SlurmSSHConfig.from_env())
    with pytest.raises(RuntimeError):
        await cli.run("exit 3", check=True)


@pytest.mark.asyncio
async def test_local_write_file(tmp_path):
    cli = SlurmSSHClient(SlurmSSHConfig.from_env())
    p = tmp_path / "sub" / "f.sh"
    await cli.write_file(str(p), "echo ok\n")
    assert p.read_text() == "echo ok\n"
    assert os.access(p, os.X_OK)
