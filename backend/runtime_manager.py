import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


SHARED_DEPS = [
    "fastapi",
    "pydantic",
    "numpy",
    "pillow",
    "requests",
    "websockets",
    "python-dotenv",
    "opencv-python",
]

ENGINE_DEPS: Dict[str, List[str]] = {
    "tesseract": ["pytesseract"],
    "paddleocr": ["paddleocr", "paddlepaddle"],
    "easyocr": ["easyocr", "torch", "torchvision"],
    "rapidocr": ["rapidocr-onnxruntime"],
    "trocr": ["transformers", "torch", "sentencepiece"],
    "mmocr": [
        "mmengine>=0.10.7,<1.0.0",
        "mmcv>=2.0.0rc4,<2.1.0",
        "mmdet>=3.0.0rc5,<3.2.0",
        "mmocr>=1.0.1,<2.0.0",
        "requests",
    ],
    "nougat": ["nougat-ocr", "pytorch-lightning"],
    "surya": ["surya-ocr"],
    "doctr": ["python-doctr"],
    "kerasocr": [
        "numpy<2.0.0",
        "tensorflow<2.19.0",
        "keras-ocr>=0.9.3",
        "requests",
    ],
    "microsoft_ocr": ["requests"],
    "google_vision": ["google-cloud-vision"],
}


@dataclass
class RuntimeSpec:
    engine: str
    preferred_versions: List[str]
    heavy: bool = False


ENGINE_RUNTIME_SPECS = [
    RuntimeSpec("tesseract", ["3.12", "3.11"]),
    RuntimeSpec("paddleocr", ["3.12", "3.11"]),
    RuntimeSpec("easyocr", ["3.12", "3.11"]),
    RuntimeSpec("rapidocr", ["3.12", "3.11"]),
    RuntimeSpec("trocr", ["3.12", "3.11"], heavy=True),
    RuntimeSpec("mmocr", ["3.11"], heavy=True),
    RuntimeSpec("nougat", ["3.12", "3.11"], heavy=True),
    RuntimeSpec("surya", ["3.12", "3.11"], heavy=True),
    RuntimeSpec("doctr", ["3.12", "3.11"], heavy=True),
    RuntimeSpec("kerasocr", ["3.11"], heavy=True),
    RuntimeSpec("microsoft_ocr", ["3.12", "3.11"]),
    RuntimeSpec("google_vision", ["3.12", "3.11"]),
]


class RuntimeManager:
    def __init__(self, backend_root: Path):
        self.backend_root = backend_root
        self.runtime_root = backend_root / "runtimes"
        self.runtime_root.mkdir(parents=True, exist_ok=True)

    def detect_pythons(self) -> Dict[str, str]:
        versions: Dict[str, str] = {}
        try:
            proc = subprocess.run(["py", "-0p"], capture_output=True, text=True, check=False)
            for line in (proc.stdout or "").splitlines():
                line = line.strip()
                if not line:
                    continue
                m = re.match(r"^-V:(\d+\.\d+)(?:-[^ ]+)?\s+(.+)$", line.replace("*", "").strip())
                if not m:
                    continue
                tag = m.group(1).strip()
                exe = m.group(2).strip().strip('"')
                if tag.startswith("3.") and self._is_runnable_python(exe):
                    versions[tag] = exe
        except Exception:
            pass

        current_tag = f"{sys.version_info.major}.{sys.version_info.minor}"
        current_exe = str(Path(sys.executable).resolve())
        if self._is_runnable_python(current_exe):
            versions.setdefault(current_tag, current_exe)

        fallback = shutil.which("python")
        if fallback and current_tag not in versions and self._is_runnable_python(fallback):
            versions[current_tag] = fallback
        return versions

    def _is_runnable_python(self, exe_path: str) -> bool:
        try:
            if not Path(exe_path).exists():
                return False
            proc = subprocess.run([exe_path, "--version"], capture_output=True, text=True, check=False)
            return proc.returncode == 0
        except Exception:
            return False

    def pick_python(self, preferred: List[str], available: Dict[str, str]) -> Optional[str]:
        for version in preferred:
            if version in available:
                return available[version]
        for version in sorted(available.keys(), reverse=True):
            if version.startswith("3."):
                return available[version]
        return None

    def venv_python(self, venv_path: Path) -> Path:
        if sys.platform == "win32":
            return venv_path / "Scripts" / "python.exe"
        return venv_path / "bin" / "python"

    def ensure_venv(self, engine: str, python_exe: str) -> Path:
        venv_path = self.runtime_root / engine
        if not self.venv_python(venv_path).exists():
            subprocess.run([python_exe, "-m", "venv", str(venv_path)], check=True)
        return self.venv_python(venv_path)

    def install_deps(self, python_exe: Path, engine: str) -> None:
        subprocess.run([str(python_exe), "-m", "pip", "install", "--upgrade", "pip"], check=True)
        subprocess.run([str(python_exe), "-m", "pip", "install", *SHARED_DEPS], check=True)
        deps = ENGINE_DEPS.get(engine, [])
        if deps:
            subprocess.run([str(python_exe), "-m", "pip", "install", *deps], check=True)

    def validate_runtime(self, engine: str, python_exe: Path) -> bool:
        script = self.backend_root / "scripts" / "external_engine_runner.py"
        image = self.backend_root / "temp" / "runtime_probe.png"
        image.parent.mkdir(parents=True, exist_ok=True)
        self._make_probe_image(image)
        proc = subprocess.run(
            [
                str(python_exe),
                str(script),
                "--engine",
                engine,
                "--image",
                str(image),
                "--language",
                "en",
                "--use-gpu",
                "false",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0

    def _make_probe_image(self, path: Path) -> None:
        import cv2
        import numpy as np

        img = np.ones((180, 700, 3), dtype=np.uint8) * 255
        cv2.putText(img, "OCR Runtime Probe 123", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 3)
        cv2.imwrite(str(path), img)

    def bootstrap(self) -> Dict[str, Dict[str, str]]:
        available = self.detect_pythons()
        result: Dict[str, Dict[str, str]] = {}
        for spec in ENGINE_RUNTIME_SPECS:
            python_exe = self.pick_python(spec.preferred_versions, available)
            if not python_exe:
                result[spec.engine] = {"status": "INCOMPATIBLE_PYTHON", "reason": "No compatible interpreter found"}
                continue
            try:
                venv_python = self.ensure_venv(spec.engine, python_exe)
                self.install_deps(venv_python, spec.engine)
                valid = self.validate_runtime(spec.engine, venv_python)
                result[spec.engine] = {
                    "status": "READY" if valid else "FAILED",
                    "python": str(venv_python),
                }
            except Exception as exc:
                result[spec.engine] = {"status": "FAILED", "reason": str(exc)}
        return result

    def write_env_mapping(self, result: Dict[str, Dict[str, str]]) -> Path:
        mapping = {}
        for engine, info in result.items():
            if info.get("status") == "READY" and info.get("python"):
                mapping[engine] = info["python"]
        output = self.backend_root / "storage" / "models" / "runtime_map.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(mapping, indent=2), encoding="utf-8")
        return output
