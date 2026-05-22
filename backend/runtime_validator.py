import json
from pathlib import Path

from runtime_manager import RuntimeManager


def validate_runtimes() -> dict:
    backend_root = Path(__file__).resolve().parent
    manager = RuntimeManager(backend_root)
    result = manager.bootstrap()
    manager.write_env_mapping(result)

    report_file = backend_root / "storage" / "models" / "runtime_validation.json"
    report_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    report = validate_runtimes()
    for engine, info in report.items():
        status = info.get("status", "UNKNOWN")
        if status == "READY":
            print(f"[OK] {engine} inference passed")
        else:
            reason = info.get("reason", "")
            print(f"[{status}] {engine} {reason}".strip())
