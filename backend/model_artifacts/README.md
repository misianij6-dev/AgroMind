# Model artefacts

Models are trained in Google Colab (or locally for the small yield model). The deployed disease model (`disease/`, ONNX,
~17 MB) and yield model (`yield/`, compressed random forest, ~2.8 MB) are committed so the
Docker image ships with them; larger artefacts should be kept out of git. Each module folder receives the
files written by its notebook in `ml-training/notebooks/`:

| Folder | Files | Produced by |
|---|---|---|
| `disease/` | `disease_model.onnx`, `class_names.json`, `metadata.json` | `01_disease_detection.ipynb` |
| `yield/` | `yield_model.joblib`, `metadata.json` | `03_crop_yield_prediction.ipynb` |
| `planting/`, `irrigation/`, `suitability/` | none yet: these modules use documented agronomic methods | – |

## Trust and loading rules (FR-071)
The backend loads a model only when **all** of these hold:
1. `metadata.json` names an artefact file inside the module folder;
2. the file's SHA-256 equals `metadata.json` → `sha256`;
3. that hash is listed for the module in `trusted_models.json`, which is committed and code-reviewed.

To deploy a model: copy the files in, review the notebook's evaluation, add the printed hash to `trusted_models.json`,
install the runtime (`onnxruntime` for disease; `scikit-learn` (same version as in `metadata.json`) for yield), and restart.
Without a trusted model, the disease endpoint reports that the model is unavailable instead of guessing, and the yield
module uses its clearly labelled agronomic baseline.
