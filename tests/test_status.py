import pytest

from visor_tools.slurm.tools.status import map_state, status
from visor_tools.slurm.ssh_client import reset_client_for_tests


@pytest.fixture(autouse=True)
def _local_mode(monkeypatch):
    monkeypatch.setenv("VISOR_SLURM_MODE", "local")
    reset_client_for_tests()
    yield
    reset_client_for_tests()


def test_map_state_basic():
    assert map_state("PENDING") == "PENDING"
    assert map_state("RUNNING") == "RUNNING"
    assert map_state("COMPLETED") == "COMPLETED"
    assert map_state("FAILED") == "FAILED"
    assert map_state("CANCELLED+") == "CANCELLED"
    assert map_state("OUT_OF_MEMORY") == "FAILED"
    assert map_state("BOGUS") == "UNKNOWN"
    assert map_state("") == "UNKNOWN"


@pytest.mark.asyncio
async def test_local_status_is_completed():
    s = await status("local-visor-test-aaaa")
    assert s.state == "COMPLETED"
