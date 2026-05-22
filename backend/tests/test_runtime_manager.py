from pathlib import Path

from runtime_manager import RuntimeManager


def test_detect_pythons_returns_current_runtime():
    manager = RuntimeManager(Path(__file__).resolve().parents[1])
    runtimes = manager.detect_pythons()
    assert isinstance(runtimes, dict)
    assert len(runtimes) >= 1
