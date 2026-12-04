"""Crop disease detection (FR-015 to FR-024; section 6.1).

The image is validated (type, size, decodability, dimensions), checked for quality (blur, exposure),
preprocessed exactly as recorded in the model metadata, and classified by the deployed, trusted model.
Low-confidence or out-of-scope results are reported as such (FR-022). Without a deployed model the
service reports that the model is unavailable instead of guessing (NFR-008).
"""

from __future__ import annotations

import io
import uuid
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings
from app.ml.model_manager import ModelUnavailable, get_model_manager
from app.services.disease_guidance import DISCLAIMER, GUIDANCE, crop_of

ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
MIN_SIDE = 64
CONFIDENCE_THRESHOLD = 0.60
MARGIN_THRESHOLD = 0.15


class ImageRejected(Exception):
    pass


def validate_image(data: bytes) -> Image.Image:
    s = get_settings()
    if not data:
        raise ImageRejected("The file is empty.")
    if len(data) > s.max_upload_bytes:
        raise ImageRejected(f"The image is larger than {s.max_upload_bytes // (1024 * 1024)} MB.")
    try:
        probe = Image.open(io.BytesIO(data))
        fmt = probe.format
        probe.verify()
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ImageRejected("The file is not a readable image.") from None
    if fmt not in ALLOWED_FORMATS:
        raise ImageRejected("Only JPEG, PNG and WebP images are supported.")
    img = Image.open(io.BytesIO(data))
    if img.width * img.height > 40_000_000:
        raise ImageRejected("The image resolution is too large.")
    img = ImageOps.exif_transpose(img).convert("RGB")
    if min(img.size) < MIN_SIDE:
        raise ImageRejected(f"The image is too small; please use at least {MIN_SIDE}×{MIN_SIDE} pixels.")
    return img


def quality_check(img: Image.Image) -> list[str]:
    g = np.asarray(img.convert("L").resize((256, 256)), dtype=np.float32)
    issues = []
    lap = g[1:-1, 1:-1] * -4 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    if lap.var() < 40:
        issues.append("The image looks blurry. Hold the camera steady and focus on one leaf.")
    mean = g.mean()
    if mean < 40:
        issues.append("The image is very dark. Take the photo in daylight.")
    elif mean > 225:
        issues.append("The image is over-exposed. Avoid direct glare on the leaf.")
    return issues


def preprocess(img: Image.Image, meta: dict) -> np.ndarray:
    size = int(meta.get("input_size", 224))
    arr = np.asarray(img.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    norm = meta.get("normalization", "imagenet")
    if norm == "imagenet":
        arr = (arr - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array([0.229, 0.224, 0.225], dtype=np.float32)
    elif norm == "minus1_1":
        arr = arr * 2 - 1
    if meta.get("layout", "NCHW") == "NCHW":
        arr = arr.transpose(2, 0, 1)
    return arr[None, ...].astype(np.float32)


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max())
    return e / e.sum()


def store_image(img: Image.Image, user_id: str) -> str:
    """Re-encode (strips metadata/EXIF and any embedded payload) and store under a random name."""
    s = get_settings()
    folder = Path(s.upload_dir) / user_id
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    img.thumbnail((1024, 1024))
    img.save(folder / name, "JPEG", quality=85)
    return f"{user_id}/{name}"


def predict(data: bytes, selected_crop: str | None, user_id: str, store: bool = True) -> dict:
    img = validate_image(data)
    issues = quality_check(img)
    mm = get_model_manager()
    try:
        model, meta = mm.get("disease")
    except ModelUnavailable as e:
        return {"status": "model_unavailable", "message": "The disease detection model is not available on this "
                f"server right now. {e}", "quality_issues": issues, "disclaimer": DISCLAIMER}

    classes: list[str] = meta["classes"]
    x = preprocess(img, meta)
    if meta.get("framework") == "onnx":
        out = model.run(None, {model.get_inputs()[0].name: x})[0][0]
    else:  # keras
        out = np.asarray(model.predict(x, verbose=0))[0]
    probs = _softmax(out) if meta.get("outputs_logits", True) else out
    order = np.argsort(probs)[::-1]

    candidates = []
    for i in order:
        if selected_crop and crop_of(classes[i]) != selected_crop:
            continue
        candidates.append(int(i))
    supported_crops = sorted({c for c in (crop_of(k) for k in classes) if c})
    if selected_crop and not candidates:
        return {"status": "unsupported_crop", "message": f"The disease model does not support {selected_crop} yet. "
                f"Supported crops: {', '.join(supported_crops)}.", "supported_crops": supported_crops,
                "disclaimer": DISCLAIMER}
    if selected_crop:
        sub = probs[candidates]
        crop_mass = float(sub.sum())
        sub = sub / sub.sum()
        ranked = [(classes[candidates[j]], float(sub[j])) for j in range(len(candidates))]
    else:
        crop_mass = 1.0
        ranked = [(classes[i], float(probs[i])) for i in order]

    top_name, top_p = ranked[0]
    second_p = ranked[1][1] if len(ranked) > 1 else 0.0
    uncertain = top_p < CONFIDENCE_THRESHOLD or (top_p - second_p) < MARGIN_THRESHOLD or bool(issues)
    out_of_scope = selected_crop is not None and crop_mass < 0.3
    g = GUIDANCE.get(top_name, {"name": top_name.replace("___", " - ").replace("_", " "), "healthy": "healthy" in top_name.lower(),
                                "summary": "", "actions": []})
    image_ref = store_image(img, user_id) if store else None
    if out_of_scope:
        message = ("The image does not look like the selected crop, or it may show something the model was not trained "
                   "on. Please retake the photo of a single leaf, or confirm the crop.")
    elif uncertain:
        message = "The model is not confident about this image. Treat the result as a possibility, not a conclusion."
    else:
        message = f"Most likely: {g['name']}."

    return {
        "status": "ok",
        "predicted_class": top_name,
        "display_name": g["name"],
        "crop": crop_of(top_name),
        "healthy": g.get("healthy", False),
        "confidence": round(top_p, 3),
        "confidence_level": "low" if uncertain or out_of_scope else ("high" if top_p >= 0.85 else "medium"),
        "uncertain": uncertain,
        "out_of_scope": out_of_scope,
        "message": message,
        "top_predictions": [{"class": n, "display_name": GUIDANCE.get(n, {}).get("name", n), "probability": round(p, 3)}
                            for n, p in ranked[:3]],
        "guidance": {"summary": g.get("summary", ""), "actions": g.get("actions", [])},
        "quality_issues": issues,
        "image_reference": image_ref,
        "model": {"name": meta.get("model_name"), "version": meta.get("version")},
        "method_version": meta.get("version"),
        "supported_crops": supported_crops,
        "disclaimer": DISCLAIMER,
        "created_at": datetime.now(UTC).isoformat(),
    }
