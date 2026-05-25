import pytest

from visor_tools.slurm.tools.partitions import capacity, partitions
from visor_tools.slurm.ssh_client import reset_client_for_tests


@pytest.fixture(autouse=True)
def _local_mode(monkeypatch):
    monkeypatch.setenv("VISOR_SLURM_MODE", "local")
    reset_client_for_tests()
    yield
    reset_client_for_tests()


@pytest.mark.asyncio
async def test_local_capacity_returns_cpu_count():
    c = await capacity("cpu")
    assert c.partition == "cpu"
    assert c.idle_cpus >= 1
    assert c.total_cpus == c.idle_cpus


@pytest.mark.asyncio
async def test_local_partitions_returns_cpu_count():
    c = await partitions("cpu")
    assert c.partition == "cpu"
    assert c.idle_cpus >= 1
