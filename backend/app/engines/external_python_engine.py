"""
External Python OCR engine bridge.

Runs a concrete OCR engine inside a separate Python environment and
returns structured OCR results to the main backend process.
"""
import json
import logging
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseOCREngine, OCRResult

logger = logging.getLogger(__name__)


class ExternalPythonOCREngine(BaseOCREngine):
    """Proxy engine that delegates OCR work to another Python executable."""

    def __init__(
        self,
        engine_key: str,
        display_name: str,
        python_executable: str,
        runner_script: str,
        use_gpu: bool = True,
        device: Optional[str] = None,
        supported_languages: Optional[List[str]] = None,
        model_size_mb: int = 0,
    ):
        super().__init__(use_gpu=use_gpu, device=device)
        self.engine_key = engine_key
        self.engine_name = f"{display_name} (external)"
        self.python_executable = python_executable
        self.runner_script = runner_script
        self.supported_languages = supported_languages or []
        self.model_size_mb = model_size_mb
        self.model_version = "external-runtime"

    def initialize(self) -> bool:
        exe = Path(self.python_executable)
        runner = Path(self.runner_script)
        if not exe.exists():
            logger.error(f"External Python not found: {self.python_executable}")
            return False
        if not runner.exists():
            logger.error(f"External runner script not found: {self.runner_script}")
            return False
        self.initialized = True
        return True

    def _run_external(
        self,
        image_path: str,
        language: str,
    ) -> Dict[str, Any]:
        cmd = [
            self.python_executable,
            self.runner_script,
            "--engine",
            self.engine_key,
            "--image",
            image_path,
            "--language",
            language,
            "--use-gpu",
            "true" if self.use_gpu else "false",
        ]

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
        stdout = (proc.stdout or "").strip()
        stderr = (proc.stderr or "").strip()
        payload: Dict[str, Any] = {}
        if stdout:
            try:
                payload = json.loads(stdout)
            except json.JSONDecodeError:
                # Some runtimes print auxiliary logs on stdout; recover the final JSON line.
                lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
                parsed = None
                for candidate in reversed(lines):
                    if not (candidate.startswith("{") and candidate.endswith("}")):
                        continue
                    try:
                        parsed = json.loads(candidate)
                        break
                    except json.JSONDecodeError:
                        continue
                if parsed is not None:
                    payload = parsed
                else:
                    payload = {"ok": False, "error": f"Invalid runner output: {stdout[:500]}"}

        if proc.returncode != 0:
            err = payload.get("error") if payload else None
            msg = err or stderr or f"External OCR runner failed with code {proc.returncode}"
            raise RuntimeError(msg)

        if not payload.get("ok"):
            raise RuntimeError(payload.get("error", "External OCR runner returned failure"))

        return payload

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        if not self.initialized and not self.initialize():
            return OCRResult(
                text="",
                confidence=0.0,
                language=language,
                processing_time=0.0,
                raw_data={"error": "External engine initialization failed"},
            )

        payload = self._run_external(image_path, language)
        return OCRResult(
            text=payload.get("text", ""),
            confidence=float(payload.get("confidence", 0.0)),
            language=payload.get("language", language),
            processing_time=float(payload.get("processing_time", 0.0)),
            raw_data=payload.get("raw_data", {}),
        )

    def extract_batch(self, image_paths: List[str], language: str = "en") -> List[OCRResult]:
        return [self.extract(path, language) for path in image_paths]

    def get_supported_languages(self) -> List[str]:
        return self.supported_languages

    def get_confidence(self) -> float:
        return getattr(self, "_last_confidence", 0.0)

    def is_gpu_enabled(self) -> bool:
        return self.use_gpu and self.initialized

    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        times: List[float] = []
        for _ in range(num_iterations):
            result = self.extract(test_image_path)
            times.append(result.processing_time)

        if not times:
            return {"engine": self.engine_name, "error": "No benchmark data"}

        return {
            "engine": self.engine_name,
            "avg_time_seconds": sum(times) / len(times),
            "min_time_seconds": min(times),
            "max_time_seconds": max(times),
            "iterations": num_iterations,
            "gpu_enabled": self.is_gpu_enabled(),
        }
