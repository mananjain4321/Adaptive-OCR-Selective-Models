import json
from pathlib import Path

from runtime_manager import RuntimeManager


def bootstrap() -> dict:
    manager = RuntimeManager(Path(__file__).resolve().parent)
    result = manager.bootstrap()
    manager.write_env_mapping(result)
    report = Path(__file__).resolve().parent / "storage" / "models" / "runtime_bootstrap.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(bootstrap(), indent=2))
