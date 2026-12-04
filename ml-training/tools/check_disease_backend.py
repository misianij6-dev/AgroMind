"""Check a trained disease model through the backend's own preprocessing (run with the backend's Python).

    cd backend && python ../ml-training/tools/check_disease_backend.py ../ml-training/datasets/disease_cache/test_files.json

Uses app.services.disease.preprocess and onnxruntime exactly as the API does, on held-out test images, and prints
the accuracy. A large gap from the training script's test accuracy means the two pipelines differ.
"""

import json
import pathlib
import sys

import numpy as np
import onnxruntime as ort
from PIL import Image

sys.path.insert(0, str(pathlib.Path.cwd()))
from app.services.disease import preprocess  # noqa: E402

folder = pathlib.Path("model_artifacts/disease")
meta = json.loads((folder / "metadata.json").read_text())
sess = ort.InferenceSession(str(folder / meta["artifact"]), providers=["CPUExecutionProvider"])
tests = json.loads(pathlib.Path(sys.argv[1]).read_text())
rng = np.random.default_rng(0)
pick = rng.choice(len(tests), size=min(int(sys.argv[2]) if len(sys.argv) > 2 else 600, len(tests)), replace=False)
correct = 0
for i in pick:
    path, label = tests[i]
    x = preprocess(Image.open(path).convert("RGB"), meta)
    correct += int(sess.run(None, {sess.get_inputs()[0].name: x})[0][0].argmax()) == label
acc = correct / len(pick)
print(json.dumps({"images": len(pick), "backend_pipeline_accuracy": round(acc, 4),
                  "training_test_accuracy": meta["metrics"]["accuracy"]}))
sys.exit(0 if acc >= meta["metrics"]["accuracy"] - 0.02 else 1)
