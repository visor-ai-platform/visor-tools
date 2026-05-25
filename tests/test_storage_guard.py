import pytest

from visor_tools.storage._guard import _check


def test_check_accepts_under_prefix(monkeypatch, tmp_path):
    monkeypatch.setenv("VISOR_STORAGE_PREFIX", str(tmp_path))
    _check(str(tmp_path / "a" / "b.json"))


def test_check_rejects_outside_prefix(monkeypatch, tmp_path):
    monkeypatch.setenv("VISOR_STORAGE_PREFIX", str(tmp_path))
    with pytest.raises(ValueError):
        _check("/etc/passwd")


def test_check_rejects_dotdot(monkeypatch, tmp_path):
    monkeypatch.setenv("VISOR_STORAGE_PREFIX", str(tmp_path))
    with pytest.raises(ValueError):
        _check(str(tmp_path) + "/../etc/passwd")


def test_check_rejects_shell_meta(monkeypatch, tmp_path):
    monkeypatch.setenv("VISOR_STORAGE_PREFIX", str(tmp_path))
    with pytest.raises(ValueError):
        _check(str(tmp_path) + "/a;b")


def test_check_rejects_relative(monkeypatch, tmp_path):
    monkeypatch.setenv("VISOR_STORAGE_PREFIX", str(tmp_path))
    with pytest.raises(ValueError):
        _check("relative/path")
