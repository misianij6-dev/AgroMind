"""Model artefact manager (FR-069, FR-071, NFR-004, NFR-024).

Layout: model_artifacts/<module>/metadata.json + the artefact file named in metadata["artifact"].
A model is loaded only if:
  1. metadata.json exists and names an artefact inside the module folder,
  2. the artefact's SHA-256 equals metadata["sha256"], and
  3. that hash is listed for the module in model_artifacts/trusted_models.json (committed, reviewed allowlist).
Joblib/pickle files can execute code when loaded, so this check happens before any deserialisation.
Models are loaded lazily once and cached for the life of the process.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from pathlib import Path
from typing import Any

from app.core.config import get_settings

log = logging.getLogger(__name__)
MODULES = ["disease", "planting", "yield", "irrigation", "suitability"]


class ModelUnavailable(Exception):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class ModelManager:
    def __init__(self, root: Path | None = None):
        self.root = root or get_settings().artifacts_dir
        self._cache: dict[str, tuple[Any, dict]] = {}
        self._lock = threading.Lock()

    def _trusted(self) -> dict[str, list[str]]:
        p = self.root / "trusted_models.json"
        if not p.exists():
            return {}
        try:
            return json.loads(p.read_text())
        except json.JSONDecodeError:
            log.error("trusted_models.json is not valid JSON; no models will be loaded")
            return {}

    def metadata(self, module: str) -> dict | None:
        p = self.root / module / "metadata.json"
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text())
        except json.JSONDecodeError:
            return None

    def status(self, module: str) -> dict:
        meta = self.metadata(module)
        if meta is None:
            return {"module": module, "available": False, "reason": "No trained model has been deployed for this module."}
        try:
            self._verify(module, meta)
        except ModelUnavailable as e:
            return {"module": module, "available": False, "reason": str(e), "model_name": meta.get("model_name"),
                    "version": meta.get("version")}
        return {"module": module, "available": True, "model_name": meta.get("model_name"), "version": meta.get("version"),
                "framework": meta.get("framework"), "metrics": meta.get("metrics"),
                "training_dataset": meta.get("training_dataset"), "loaded": module in self._cache}

    def _verify(self, module: str, meta: dict) -> Path:
        name = meta.get("artifact")
        if not name or "/" in name or "\\" in name or name.startswith("."):
            raise ModelUnavailable("Model metadata does not name a valid artefact file.")
        path = (self.root / module / name).resolve()
        if path.parent != (self.root / module).resolve() or not path.exists():
            raise ModelUnavailable("The model artefact file is missing.")
        digest = sha256_file(path)
        if digest != meta.get("sha256"):
            raise ModelUnavailable("The model artefact does not match its recorded checksum.")
        if digest not in self._trusted().get(module, []):
            raise ModelUnavailable("The model artefact is not on the trusted-model allowlist.")
        return path

    def get(self, module: str) -> tuple[Any, dict]:
        if module in self._cache:
            return self._cache[module]
        with self._lock:
            if module in self._cache:
                return self._cache[module]
            meta = self.metadata(module)
            if meta is None:
                raise ModelUnavailable("No trained model has been deployed for this module.")
            path = self._verify(module, meta)
            model = self._load(path, meta)
            self._cache[module] = (model, meta)
            log.info("loaded model %s %s", meta.get("model_name"), meta.get("version"))
            return self._cache[module]

    @staticmethod
    def _load(path: Path, meta: dict) -> Any:
        fw = meta.get("framework")
        try:
            if fw == "onnx":
                import onnxruntime as ort  # type: ignore

                return ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
            if fw == "sklearn-joblib":
                import joblib  # type: ignore

                return joblib.load(path)
            if fw == "keras":
                import keras  # type: ignore

                return keras.saving.load_model(path)
        except ImportError as e:
            raise ModelUnavailable(f"The runtime for this model ({fw}) is not installed on the server.") from e
        raise ModelUnavailable(f"Unsupported model framework: {fw}")


_manager: ModelManager | None = None


def get_model_manager() -> ModelManager:
    global _manager
    if _manager is None:
        _manager = ModelManager()
    return _manager


def set_model_manager(m: ModelManager | None) -> None:
    global _manager
    _manager = m
