"""Generates the AgroMind Colab notebooks (spec section 9.2) from readable Python cell lists.
Run:  python ml-training/tools/build_notebooks.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "notebooks"


def nb(cells):
    return {
        "cells": [
            {"cell_type": t, "metadata": {}, "source": src.strip("\n").splitlines(keepends=True),
             **({"outputs": [], "execution_count": None} if t == "code" else {})}
            for t, src in cells
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                     "language_info": {"name": "python"}, "colab": {"provenance": []},
                     "accelerator": "GPU"},
        "nbformat": 4, "nbformat_minor": 5,
    }


M, C = "markdown", "code"

COMMON_EXPORT = r'''
import hashlib, json, datetime, pathlib
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
'''

notebooks = {}

notebooks["01_disease_detection.ipynb"] = [
    (M, """# 01 · Crop disease detection (MobileNetV3 transfer learning)

**Task:** image classification of maize, potato and tomato leaves into healthy/disease classes (spec 6.1).
**Dataset:** PlantVillage (Hughes & Salathé, 2015), CC BY-SA 3.0 (images: CC0 per original release; verify the copy you use).
**Output:** `disease_model.onnx`, `class_names.json`, `metadata.json` for `backend/model_artifacts/disease/`.

> PlantVillage images are lab photos on plain backgrounds. Results here **do not** show field performance.
> Validate on real field photos (step 9) before trusting the model on farms. Beans are not in PlantVillage."""),
    (M, """**Run in Colab:** [open this notebook](https://colab.research.google.com/github/misianij6-dev/AgroMind/blob/main/ml-training/notebooks/01_disease_detection.ipynb),
then *Runtime → Change runtime type → T4 GPU* and *Runtime → Run all*. About 25–40 minutes on a T4.
The last cell downloads `disease_artifacts.zip`."""),
    (C, "!pip -q install onnx onnxruntime onnxscript scikit-learn matplotlib"),
    (C, r'''
import torch
assert torch.cuda.is_available(), "No GPU: Runtime > Change runtime type > T4 GPU, then run again."
print(torch.__version__, torch.cuda.get_device_name(0))
'''),
    (M, "## 1. Load the documented dataset\nThe GitHub copy is the reference release. Only the classes for the AgroMind crops are kept."),
    (C, r'''
import os, random, pathlib, numpy as np, torch
SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
if not pathlib.Path("PlantVillage-Dataset").exists():
    # sparse checkout: only raw/color for maize, potato and tomato (about 1/6 of the repository)
    !git clone --depth 1 --filter=blob:none --sparse https://github.com/spMohanty/PlantVillage-Dataset.git
    !cd PlantVillage-Dataset && git sparse-checkout set --no-cone "raw/color/Corn_*" "raw/color/Potato___*" "raw/color/Tomato___*"
ROOT = pathlib.Path("PlantVillage-Dataset/raw/color")
KEEP = [d.name for d in sorted(ROOT.iterdir()) if d.name.split("___")[0] in ("Corn_(maize)", "Potato", "Tomato")]
print(len(KEEP), "classes"); [print(k, len(list((ROOT/k).glob("*")))) for k in KEEP]
'''),
    (M, "## 2–4. Explore, preprocess and split\nPlantVillage contains several photos of the *same leaf*. Filenames look like `<random uuid>___RS_GLSp 4655.JPG`; the uuid differs per file, while the part after `___` is the original photo number, and `copy`/`copy 2` files are duplicates of that photo. Images are grouped by class + photo number (copies folded together) before splitting, so the same photo never appears in both train and test (leakage control). Some classes (e.g. maize common rust) have no uuid at all, which is why grouping must not use the filename prefix. The split is checked so every class is present in train, validation and test."),
    (C, r'''
import re, collections
from sklearn.model_selection import GroupShuffleSplit
def photo_id(stem):
    """'uuid___RS_GLSp 4655 copy 2' -> 'rs_glsp 4655' (duplicates of one photo share an id)."""
    name = stem.split("___")[-1]
    return re.sub(r"(\s+copy(\s+\d+)?)+$", "", name, flags=re.I).strip().lower()
files, labels, groups = [], [], []
for ci, k in enumerate(KEEP):
    for p in (ROOT / k).glob("*"):
        files.append(str(p)); labels.append(ci)
        groups.append(k + "/" + photo_id(p.stem))
files, labels, groups = np.array(files), np.array(labels), np.array(groups)
gss = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
trval, test = next(gss.split(files, labels, groups))
gss2 = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
tr, va = next(gss2.split(files[trval], labels[trval], groups[trval]))
train_idx, val_idx, test_idx = trval[tr], trval[va], test
print(len(train_idx), len(val_idx), len(test_idx))
assert not set(groups[train_idx]) & set(groups[test_idx])
for ci, k in enumerate(KEEP):
    n = [int((labels[s] == ci).sum()) for s in (train_idx, val_idx, test_idx)]
    print(f"{k[:44]:44} train {n[0]:5} val {n[1]:4} test {n[2]:4}")
    assert min(n) > 0, f"{k} is missing from a split: fix the grouping before training"
'''),
    (C, r'''
from torchvision import transforms, models
from torch.utils.data import Dataset, DataLoader
from PIL import Image
MEAN, STD, SIZE = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225], 224
train_tf = transforms.Compose([transforms.RandomResizedCrop(SIZE, scale=(0.6, 1)), transforms.RandomHorizontalFlip(),
    transforms.ColorJitter(0.3, 0.3, 0.3, 0.05), transforms.RandomRotation(20), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
eval_tf = transforms.Compose([transforms.Resize((SIZE, SIZE)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
class DS(Dataset):
    # keeps its own references to the paths and labels, so later cells cannot shadow them
    def __init__(s, idx, tf): s.idx, s.tf, s.paths, s.labels = idx, tf, files, labels
    def __len__(s): return len(s.idx)
    def __getitem__(s, i):
        j = s.idx[i]; return s.tf(Image.open(s.paths[j]).convert("RGB")), s.labels[j]
dl = lambda idx, tf, sh: DataLoader(DS(idx, tf), batch_size=64, shuffle=sh, num_workers=os.cpu_count() or 2, pin_memory=True)
train_dl, val_dl, test_dl = dl(train_idx, train_tf, True), dl(val_idx, eval_tf, False), dl(test_idx, eval_tf, False)
'''),
    (M, "## 5–6. Baseline and candidate model\nBaseline: frozen ImageNet features + linear head. Candidate: fine-tune the last blocks. Note: inference must use exactly the resize (bilinear 224×224, no crop) and ImageNet normalisation recorded in the metadata, which the backend reproduces."),
    (C, r'''
dev = "cuda" if torch.cuda.is_available() else "cpu"
def make(finetune):
    m = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.IMAGENET1K_V2)
    for p in m.parameters(): p.requires_grad = False
    if finetune:
        for p in m.features[-4:].parameters(): p.requires_grad = True
    m.classifier[3] = torch.nn.Linear(m.classifier[3].in_features, len(KEEP))
    return m.to(dev)
def run(model, epochs, lr):
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    best, state = 0, None
    for ep in range(epochs):
        model.train()
        for x, y in train_dl:
            x, y = x.to(dev), y.to(dev); opt.zero_grad()
            torch.nn.functional.cross_entropy(model(x), y, label_smoothing=0.05).backward(); opt.step()
        sched.step(); acc = evaluate(model, val_dl)[0]
        print(f"epoch {ep+1} val acc {acc:.4f}")
        if acc > best: best, state = acc, {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(state); return model
@torch.no_grad()
def evaluate(model, loader):
    model.eval(); ys, ps = [], []
    for x, y in loader:
        ps.append(model(x.to(dev)).softmax(1).cpu()); ys.append(y)
    p = torch.cat(ps); y = torch.cat(ys)
    return (p.argmax(1) == y).float().mean().item(), y.numpy(), p.numpy()
baseline = run(make(False), 3, 1e-3)
candidate = run(make(True), 8, 5e-4)
'''),
    (M, "## 7. Evaluate on the held-out test set"),
    (C, r'''
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score
import matplotlib.pyplot as plt
results = {}
for name, m in [("baseline", baseline), ("candidate", candidate)]:
    acc, y, p = evaluate(m, test_dl); yh = p.argmax(1)
    results[name] = {"accuracy": acc, "macro_f1": f1_score(y, yh, average="macro"), "weighted_f1": f1_score(y, yh, average="weighted"),
                     "macro_precision": precision_score(y, yh, average="macro"), "macro_recall": recall_score(y, yh, average="macro")}
print(json.dumps(results, indent=2) if 'json' in dir() else results)
acc, y, p = evaluate(candidate, test_dl)
print(classification_report(y, p.argmax(1), target_names=KEEP, digits=3))
cm = confusion_matrix(y, p.argmax(1)); plt.figure(figsize=(10, 10)); plt.imshow(cm); plt.xticks(range(len(KEEP)), KEEP, rotation=90); plt.yticks(range(len(KEEP)), KEEP); plt.tight_layout()
'''),
    (M, "## 8–10. Save the model, class mapping and metadata\nExported to ONNX so the backend only needs `onnxruntime` (no PyTorch on the server)."),
    (C, COMMON_EXPORT + r'''
out = pathlib.Path("disease_artifacts"); out.mkdir(exist_ok=True)
import copy
export_model = copy.deepcopy(candidate).eval().cpu()   # copy: the trained model stays on the GPU
torch.onnx.export(export_model, torch.randn(1, 3, SIZE, SIZE), out / "disease_model.onnx", input_names=["input"], output_names=["logits"],
                  dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}}, opset_version=17, dynamo=False)
json.dump(KEEP, open(out / "class_names.json", "w"), indent=1)
meta = {"model_name": "AgroMind leaf disease classifier (MobileNetV3-Large)", "version": "disease-mnv3-" + datetime.date.today().strftime("%Y%m%d"),
        "framework": "onnx", "artifact": "disease_model.onnx", "sha256": sha256(out / "disease_model.onnx"),
        "classes": KEEP, "input_size": SIZE, "normalization": "imagenet", "layout": "NCHW", "outputs_logits": True,
        "training_dataset": "PlantVillage (spMohanty/PlantVillage-Dataset raw/color), maize/potato/tomato classes, leaf-grouped split",
        "metrics": {k: round(v, 4) for k, v in results["candidate"].items()}, "baseline_metrics": {k: round(v, 4) for k, v in results["baseline"].items()},
        "limitations": "Lab images on plain backgrounds; field accuracy not established. Beans not supported.",
        "created_at": datetime.datetime.utcnow().isoformat() + "Z"}
json.dump(meta, open(out / "metadata.json", "w"), indent=2); print(meta["sha256"])
'''),
    (M, "## 11. Test that the saved artefact loads and predicts like the training model"),
    (C, r'''
import onnxruntime as ort
sess = ort.InferenceSession(str(out / "disease_model.onnx"))
x, y = next(iter(test_dl)); x = x[:8]
onnx_out = sess.run(None, {"input": x.numpy()})[0]
torch_out = export_model(x).detach().numpy()
assert np.allclose(onnx_out, torch_out, atol=1e-3); print("ONNX matches PyTorch")
'''),
    (M, "## 12. Download the artefacts"),
    (C, r'''
import shutil
shutil.make_archive("disease_artifacts", "zip", out)
print("sha256 for trusted_models.json:", meta["sha256"])
from google.colab import files as colab_files   # not `files`: that name holds the image paths
colab_files.download("disease_artifacts.zip")
'''),
    (M, """## Deploy
1. Copy the three files into `backend/model_artifacts/disease/`.
2. Add the `sha256` printed above to `backend/model_artifacts/trusted_models.json` under `"disease"` (after review).
3. Install `onnxruntime` on the server. The backend verifies the checksum and allowlist before loading.

## Field validation (required before production)
Collect consented field photos from Kenyan farms, label them with an agronomist, and report the same metrics on them."""),
]

notebooks["02_planting_recommendation.ipynb"] = [
    (M, """# 02 · Planting-window recommendation

The production method (`planting-window-rules-v1`, see `backend/app/services/planting.py`) scores each start month on
season rainfall fit, establishment reliability and temperature fit from NASA POWER monthly data.

This notebook **evaluates** that method: agreement with the FAO GIEWS / World Bank crop calendars across Kenyan
locations (top-1 and top-2 agreement, the spec's metric). A learned ranking model (Random Forest / XGBoost) may replace
it only if it beats this baseline on held-out *locations*."""),
    (C, "!pip -q install requests pandas numpy"),
    (C, r'''
import requests, pandas as pd, numpy as np, calendar, math
# Representative Kenyan agricultural locations (county centroids, WGS84). Extend with more sites.
SITES = {"Nakuru": (-0.30, 36.07), "Eldoret": (0.52, 35.27), "Kitale": (1.02, 35.00), "Nyeri": (-0.42, 36.95),
         "Meru": (0.05, 37.65), "Embu": (-0.54, 37.45), "Machakos": (-1.52, 37.26), "Kisumu": (-0.09, 34.77),
         "Kakamega": (0.28, 34.75), "Bungoma": (0.56, 34.56), "Kisii": (-0.68, 34.77), "Narok": (-1.08, 35.87)}
CAL = {"maize": {3, 4, 10, 11}, "beans": {3, 4, 10, 11}, "potatoes": {3, 4, 10, 11}, "tomatoes": {2, 3, 9, 10}}
def monthly(lat, lon, y0=2015, y1=2024):
    j = requests.get("https://power.larc.nasa.gov/api/temporal/monthly/point", params=dict(parameters="PRECTOTCORR,T2M",
        community="AG", latitude=lat, longitude=lon, start=y0, end=y1, format="JSON"), timeout=60).json()
    p = j["properties"]["parameter"]; rows = []
    for k, v in p["PRECTOTCORR"].items():
        y, m = int(k[:4]), int(k[4:])
        if m == 13 or v < -900: continue
        rows.append({"year": y, "month": m, "rain_mm": v * calendar.monthrange(y, m)[1], "t_mean_c": p["T2M"][k]})
    return {"records": rows}
data = {s: monthly(*ll) for s, ll in SITES.items()}
'''),
    (C, r'''
import sys; sys.path.insert(0, "../../backend")   # when run inside the repo; in Colab, upload backend/app/services
from app.services.crop_reference import CROPS
from app.services.planting import evaluate_months
rows = []
for site, m in data.items():
    for crop in CROPS:
        ms = sorted(evaluate_months(CROPS[crop], m, irrigated=False), key=lambda w: -w["score"])
        top1 = ms[0]["start_month"]; top2 = {ms[0]["start_month"], ms[1]["start_month"]}
        near = lambda x: any(((x - c) % 12) in (0, 1, 11) for c in CAL[crop])
        rows.append({"site": site, "crop": crop, "best": calendar.month_abbr[top1], "top1_in_calendar": top1 in CAL[crop],
                     "top1_within_1_month": near(top1), "top2_hits": len(top2 & CAL[crop]) > 0, "score": ms[0]["score"]})
res = pd.DataFrame(rows); res
'''),
    (C, r'''
print(res.groupby("crop")[["top1_in_calendar", "top1_within_1_month", "top2_hits"]].mean().round(2))
print("Overall top-1 agreement:", res.top1_in_calendar.mean().round(3), " within one month:", res.top1_within_1_month.mean().round(3))
'''),
    (M, "Record the measured agreement in `docs/research/evaluation.md`. Disagreements are not automatically errors: national calendars are broad, and semi-arid sites may genuinely differ."),
]

notebooks["03_crop_yield_prediction.ipynb"] = [
    (M, """# 03 · Crop yield prediction (regression)

**Status:** the backend currently uses the documented `agronomic-yield-baseline-v1` because no validated farm- or
county-level training set is bundled. This notebook trains the replacement model once data is available.

**Data required (spec 8.1):** KNBS / Ministry of Agriculture county-season yields (t/ha) joined to NASA POWER season
weather and SoilGrids county means. Template columns are documented below; place the CSV in `ml-training/datasets/`.

**Leakage control:** chronological split (train ≤ 2019, validate 2020–21, test ≥ 2022) and a *leave-county-out* check."""),
    (C, "!pip -q install pandas numpy scikit-learn xgboost joblib matplotlib"),
    (C, r'''
import pandas as pd, numpy as np, json, joblib, hashlib, datetime
# Expected columns (one row per county x season x crop):
# county, year, season(long|short), crop(maize|beans|tomatoes|potatoes), yield_t_ha,
# season_rain_mm, season_temp_c, ph, nitrogen_g_per_kg, organic_carbon_g_per_kg, clay_percent, fertiliser(0..1), improved_seed(0..1), irrigated(0/1)
df = pd.read_csv("../datasets/kenya_county_yields.csv")
df.describe(include="all").T
'''),
    (C, r'''
df = df.dropna(subset=["yield_t_ha"]).drop_duplicates()
df = df[(df.yield_t_ha > 0) & (df.yield_t_ha < df.groupby("crop").yield_t_ha.transform(lambda s: s.quantile(0.995)))]
FEATURES = ["crop", "season_rain_mm", "season_temp_c", "ph", "nitrogen_g_per_kg", "organic_carbon_g_per_kg",
            "clay_percent", "fertiliser", "improved_seed", "irrigated"]
train, val, test = df[df.year <= 2019], df[df.year.between(2020, 2021)], df[df.year >= 2022]
print(len(train), len(val), len(test))
'''),
    (C, r'''
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
num = [f for f in FEATURES if f != "crop"]
pre = ColumnTransformer([("crop", OneHotEncoder(handle_unknown="ignore"), ["crop"]), ("num", SimpleImputer(strategy="median"), num)])
cands = {"crop_mean_baseline": None,
         "random_forest": RandomForestRegressor(n_estimators=400, min_samples_leaf=3, random_state=42),
         "xgboost": XGBRegressor(n_estimators=600, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8)}
def metrics(y, p): return {"mae": mean_absolute_error(y, p), "rmse": mean_squared_error(y, p) ** 0.5, "r2": r2_score(y, p)}
scores, fitted = {}, {}
for name, est in cands.items():
    if est is None:
        means = train.groupby("crop").yield_t_ha.mean(); p = val.crop.map(means)
    else:
        fitted[name] = Pipeline([("pre", pre), ("model", est)]).fit(train[FEATURES], train.yield_t_ha); p = fitted[name].predict(val[FEATURES])
    scores[name] = metrics(val.yield_t_ha, p)
pd.DataFrame(scores).T
'''),
    (C, r'''
best = min(fitted, key=lambda k: scores[k]["rmse"])
final = Pipeline([("pre", pre), ("model", cands[best])]).fit(pd.concat([train, val])[FEATURES], pd.concat([train, val]).yield_t_ha)
test_m = metrics(test.yield_t_ha, final.predict(test[FEATURES])); print(best, test_m)
# error by crop (spec 6.3)
test = test.assign(pred=final.predict(test[FEATURES])); print(test.groupby("crop").apply(lambda g: mean_absolute_error(g.yield_t_ha, g.pred)))
'''),
    (C, r'''
joblib.dump(final, "yield_model.joblib")
sha = hashlib.sha256(open("yield_model.joblib", "rb").read()).hexdigest()
meta = {"model_name": f"AgroMind yield regressor ({best})", "version": "yield-" + datetime.date.today().strftime("%Y%m%d"),
        "framework": "sklearn-joblib", "artifact": "yield_model.joblib", "sha256": sha, "features": FEATURES,
        "target": "yield_t_ha", "metrics": {k: round(v, 4) for k, v in test_m.items()},
        "training_dataset": "KNBS county yields + NASA POWER + SoilGrids (see datasets/README.md)", "split": "chronological"}
json.dump(meta, open("metadata.json", "w"), indent=2); print(sha)
'''),
    (M, "Copy `yield_model.joblib` and `metadata.json` to `backend/model_artifacts/yield/`, add the hash to `trusted_models.json`, and install `scikit-learn`, `xgboost`, `pandas` and `joblib` on the server. The backend then prefers the trained model over the baseline."),
]

notebooks["04_irrigation_recommendation.ipynb"] = [
    (M, """# 04 · Irrigation: validating the FAO-56 water balance

The irrigation module is agronomic, not learned (spec 6.4). This notebook checks:
1. Our Penman-Monteith ET0 against FAO-56 Example 18 (3.9 mm/day).
2. Our ET0 from NASA POWER inputs against Open-Meteo's independently computed FAO ET0 for the same days (MAE/RMSE)."""),
    (C, "!pip -q install requests pandas numpy"),
    (C, r'''
import sys; sys.path.insert(0, "../../backend")
from datetime import date, timedelta
from app.services.et0 import penman_monteith, sat_vp, daily_et0
es = (sat_vp(21.5) + sat_vp(12.3)) / 2
print("FAO-56 Example 18:", penman_monteith(21.5, 12.3, 1.409 / es * 100, 2.078, 22.07, 50.8, 100, date(2026, 7, 6)), "expected 3.9")
'''),
    (C, r'''
import requests, pandas as pd, numpy as np
lat, lon = -0.42, 36.95
end = date.today() - timedelta(days=10); start = end - timedelta(days=60)
j = requests.get("https://power.larc.nasa.gov/api/temporal/daily/point", params=dict(parameters="T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR",
    community="AG", latitude=lat, longitude=lon, start=start.strftime("%Y%m%d"), end=end.strftime("%Y%m%d"), format="JSON"), timeout=60).json()
p = j["properties"]["parameter"]; elev = j["geometry"]["coordinates"][2]
ours = {}
for d in p["T2M_MAX"]:
    row = {"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "t_max_c": p["T2M_MAX"][d], "t_min_c": p["T2M_MIN"][d], "rh_percent": p["RH2M"][d],
           "wind_2m_ms": p["WS2M"][d], "solar_mj_m2": p["ALLSKY_SFC_SW_DWN"][d]}
    if min(v for k, v in row.items() if k != "date") > -900: ours[row["date"]] = daily_et0(row, lat, elev)[0]
om = requests.get("https://archive-api.open-meteo.com/v1/archive", params=dict(latitude=lat, longitude=lon, start_date=start.isoformat(),
    end_date=end.isoformat(), daily="et0_fao_evapotranspiration", timezone="auto"), timeout=60).json()["daily"]
ref = dict(zip(om["time"], om["et0_fao_evapotranspiration"]))
df = pd.DataFrame([(d, ours[d], ref.get(d)) for d in ours if ref.get(d) is not None], columns=["date", "agromind", "open_meteo"])
print("MAE", (df.agromind - df.open_meteo).abs().mean().round(2), "RMSE", ((df.agromind - df.open_meteo) ** 2).mean() ** 0.5)
df.plot(x="date", figsize=(10, 3))
'''),
    (M, "Differences are expected: the two sources use different reanalysis inputs (NASA MERRA-2/CERES vs ERA5) and grid sizes. Report the measured MAE/RMSE in `docs/research/evaluation.md`."),
]

notebooks["05_soil_weather_suitability.ipynb"] = [
    (M, """# 05 · Soil & weather suitability

Production method: `suitability-rules-v1` (trapezoid scoring of documented crop ranges, FAO S1/S2/S3/N classes).
Evaluation (spec 14.1): agreement with an independent reference such as FAO/IIASA **GAEZ v4** suitability classes for the
same locations and crops (precision, recall, F1 per class), plus expert review of a sample.
A learned model (RF/XGBoost) is only justified if labelled suitability data exist and it beats the rules on held-out regions."""),
    (C, "!pip -q install requests pandas numpy scikit-learn"),
    (C, r'''
import sys; sys.path.insert(0, "../../backend")
import pandas as pd
from app.services.crop_reference import CROPS, trapezoid_score
# Reference table: one row per site x crop with a GAEZ class (S1..N) extracted from GAEZ v4 rasters (Theme 4, rain-fed, intermediate inputs).
ref = pd.read_csv("../datasets/gaez_reference_sites.csv")   # columns: site, lat, lon, crop, gaez_class, ph, season_rain_mm, season_temp_c, ...
ref.head()
'''),
    (C, r'''
from sklearn.metrics import classification_report
def cls(s): return "S1" if s >= 80 else "S2" if s >= 60 else "S3" if s >= 40 else "N"
def score(r):
    c = CROPS[r.crop]; f = [trapezoid_score(r.ph, c["ph"]), trapezoid_score(r.season_rain_mm, c["season_rain_mm"]), trapezoid_score(r.season_temp_c, c["temperature_c"])]
    return min(sum(f) / len(f), min(f) + 40)
ref["agromind"] = ref.apply(lambda r: cls(score(r)), axis=1)
print(classification_report(ref.gaez_class, ref.agromind, digits=3))
'''),
]

notebooks["06_data_preprocessing.ipynb"] = [
    (M, """# 06 · Data acquisition and preprocessing utilities

Reusable, documented fetchers for the external sources used by AgroMind (spec 8). Every download records source, URL,
retrieval date and units so the transformations can be reproduced at inference time.

| Source | Use | Licence | Units after transform |
|---|---|---|---|
| NASA POWER (AG community) | daily/monthly weather | Public, attribution | °C, mm/day → mm/month, MJ m⁻² day⁻¹, m s⁻¹ |
| ISRIC SoilGrids v2.0 | soil estimates 0–30 cm | CC BY 4.0 | pH, N g/kg (÷100), SOC g/kg (÷10), clay/sand % (÷10) |
| Open-Meteo | forecast & ET0 | CC BY 4.0 | mm, °C |
| FAO GIEWS crop calendar | planting reference | FAO terms | months |"""),
    (C, "!pip -q install requests pandas"),
    (C, r'''
import requests, pandas as pd, datetime, json, calendar
LOG = []
def log(source, url, params): LOG.append({"source": source, "url": url, "params": params, "retrieved_at": datetime.datetime.utcnow().isoformat() + "Z"})
def nasa_monthly(lat, lon, y0, y1):
    url = "https://power.larc.nasa.gov/api/temporal/monthly/point"; params = dict(parameters="PRECTOTCORR,T2M", community="AG", latitude=lat, longitude=lon, start=y0, end=y1, format="JSON")
    j = requests.get(url, params=params, timeout=60).json(); log("NASA POWER", url, params); p = j["properties"]["parameter"]
    return pd.DataFrame([{"year": int(k[:4]), "month": int(k[4:]), "rain_mm": v * calendar.monthrange(int(k[:4]), int(k[4:]))[1], "t_mean_c": p["T2M"][k]}
                         for k, v in p["PRECTOTCORR"].items() if int(k[4:]) != 13 and v > -900])
def soilgrids(lat, lon):
    url = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    params = [("lon", lon), ("lat", lat), ("value", "mean")] + [("property", p) for p in ("phh2o", "nitrogen", "soc", "clay", "sand")] + [("depth", d) for d in ("0-5cm", "5-15cm", "15-30cm")]
    j = requests.get(url, params=params, timeout=90).json(); log("SoilGrids", url, dict(params))
    div = {"phh2o": 10, "nitrogen": 100, "soc": 10, "clay": 10, "sand": 10}; w = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}; out = {}
    for L in j["properties"]["layers"]:
        vals = [(w[d["label"]], d["values"]["mean"] / div[L["name"]]) for d in L["depths"] if d["values"]["mean"] is not None]
        out[L["name"]] = sum(a * b for a, b in vals) / sum(a for a, _ in vals) if vals else None
    return out
print(nasa_monthly(-0.42, 36.95, 2020, 2021).head()); print(soilgrids(-0.42, 36.95)); json.dump(LOG, open("retrieval_log.json", "w"), indent=1)
'''),
]

notebooks["07_model_comparison.ipynb"] = [
    (M, """# 07 · Model comparison summary

Collects the metrics written by notebooks 01–05 into one table for the project report. Only **measured** results are
reported (spec 14.1); modules without a trained model are listed with their rule-based method version."""),
    (C, r'''
import json, pathlib, pandas as pd
rows = []
for module in ["disease", "planting", "yield", "irrigation", "suitability"]:
    p = pathlib.Path("../../backend/model_artifacts") / module / "metadata.json"
    if p.exists():
        m = json.loads(p.read_text()); rows.append({"module": module, "model": m.get("model_name"), "version": m.get("version"), **(m.get("metrics") or {})})
    else:
        rows.append({"module": module, "model": "rule-based (see backend/app/services)", "version": "-"})
pd.DataFrame(rows)
'''),
]

notebooks["08_integrated_decision_engine.ipynb"] = [
    (M, """# 08 · Integrated decision engine evaluation (DE-010, research questions 14.3)

Compares the **baseline** (separate module outputs, no prioritisation) with the **IASDS** integrated recommendation.
Design: for a sample of farms × crops, extension officers rate (blind, randomised order) which presentation leads to a
better decision, and whether conflicts/limitations were understood. Also measures sensitivity of IASDS to its weights
and to missing data (RQ3)."""),
    (C, r'''
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "../../backend")
from app.services.decision import WEIGHTS
# Weight sensitivity: perturb each weight by ±0.05 (renormalised) and measure rank changes across crops for recorded analyses.
analyses = pd.read_json("../datasets/decision_runs.json")    # export of predictions where module == "decision"
def iasds(comps, w):
    avail = {k: v for k, v in comps.items() if v is not None}; tw = sum(w[k] for k in avail)
    return sum(v * w[k] for k, v in avail.items()) / tw if tw >= 0.6 else None
'''),
    (C, r'''
from scipy.stats import kendalltau
changes = []
for k in WEIGHTS:
    for d in (-0.05, 0.05):
        w = dict(WEIGHTS); w[k] = max(0, w[k] + d); s = sum(w.values()); w = {a: b / s for a, b in w.items()}
        for farm, g in analyses.groupby("farm_id"):
            base = [iasds(c, WEIGHTS) for c in g.components]; new = [iasds(c, w) for c in g.components]
            ok = [i for i in range(len(base)) if base[i] is not None and new[i] is not None]
            if len(ok) > 2: changes.append({"weight": k, "delta": d, "tau": kendalltau([base[i] for i in ok], [new[i] for i in ok]).statistic})
pd.DataFrame(changes).groupby(["weight", "delta"]).tau.mean()
'''),
    (M, "### User study protocol\n1. Select ≥ 20 farm–crop cases with recorded soil tests.\n2. For each case, prepare the baseline view (module pages only) and the Intelligence Centre view.\n3. Experts score usefulness (1–5), correctness of the main constraint identified, and confidence.\n4. Compare with a paired Wilcoxon test. Report effect sizes; claim improvement only if supported."),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cells in notebooks.items():
        (OUT / name).write_text(json.dumps(nb(cells), indent=1), encoding="utf-8")
        print("wrote", name)


if __name__ == "__main__":
    main()
