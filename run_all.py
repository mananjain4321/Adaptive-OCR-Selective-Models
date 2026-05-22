import os
import signal
import subprocess
import sys
import threading
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def stream_output(prefix: str, proc: subprocess.Popen):
    assert proc.stdout is not None
    for line in proc.stdout:
        print(f"[{prefix}] {line.rstrip()}", flush=True)


def start_process(cmd: list[str], cwd: Path, prefix: str) -> subprocess.Popen:
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    t = threading.Thread(target=stream_output, args=(prefix, proc), daemon=True)
    t.start()
    return proc


def check_paths() -> tuple[Path, bool]:
    backend_python = BACKEND_DIR / "venv" / "Scripts" / "python.exe"
    if not backend_python.exists():
        raise FileNotFoundError(
            f"Backend venv python not found: {backend_python}\n"
            f"Create backend venv first."
        )
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    return backend_python, shutil_which(npm_cmd) is not None


def shutil_which(cmd: str) -> str | None:
    from shutil import which

    return which(cmd)


def main() -> int:
    backend_python, has_npm = check_paths()
    if not has_npm:
        print("npm not found in PATH. Install Node.js first.", flush=True)
        return 1

    if "--setup" in sys.argv:
        print("Running setup_runtime.py with backend venv python...", flush=True)
        setup = subprocess.run([str(backend_python), str(ROOT / "setup_runtime.py")], cwd=str(ROOT), check=False)
        if setup.returncode != 0:
            print("setup_runtime.py failed. Fix setup errors and retry.", flush=True)
            return setup.returncode

    print("Starting backend and frontend...", flush=True)
    backend_proc = start_process([str(backend_python), "main.py"], BACKEND_DIR, "backend")
    frontend_proc = start_process(["npm", "run", "dev"], FRONTEND_DIR, "frontend")

    children = [backend_proc, frontend_proc]

    def shutdown(*_):
        for p in children:
            if p.poll() is None:
                p.terminate()
        for p in children:
            try:
                p.wait(timeout=10)
            except Exception:
                if p.poll() is None:
                    p.kill()

    signal.signal(signal.SIGINT, shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            if backend_proc.poll() is not None:
                print(f"backend exited with code {backend_proc.returncode}", flush=True)
                shutdown()
                return backend_proc.returncode or 1
            if frontend_proc.poll() is not None:
                print(f"frontend exited with code {frontend_proc.returncode}", flush=True)
                shutdown()
                return frontend_proc.returncode or 1
            signal.pause() if os.name != "nt" else threading.Event().wait(0.5)
    except KeyboardInterrupt:
        shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
