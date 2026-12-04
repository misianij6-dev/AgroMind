# Evaluation results (measured)

Only measured results are reported here (spec 14.1). Reproduce with
`backend/.venv/Scripts/python ml-training/evaluation/run_evaluations.py` (writes `ml-training/evaluation/results.json`).
Run date for the figures below: 4 December 2026.

## Planting windows vs national crop calendar
12 Kenyan sites (Nakuru, Eldoret, Kitale, Nyeri, Meru, Embu, Machakos, Kisumu, Kakamega, Bungoma, Kisii, Narok)
× 4 crops = 48 cases; NASA POWER monthly data 2016–2025, rain-fed scoring.

| Crop | Top-1 is a calendar month | Top-1 within ±1 month | Calendar month in top-2 windows |
|---|---|---|---|
| Maize | 50.0% | 100% | 91.7% |
| Beans | 66.7% | 91.7% | 91.7% |
| Tomatoes | 8.3% | 66.7% | 50.0% |
| Potatoes | 33.3% | 91.7% | 91.7% |
| **All** | **39.6%** | **87.5%** | **81.2%** |

Interpretation: the data-driven window usually lands within a month of the national calendar, often one month later
(waiting for reliable establishment rain). Tomatoes agree least; Kenyan tomato production is often irrigated and
timed for markets, so a rain-fed score is a weak reference for it. The calendar is broad, so disagreement is not
necessarily error: field validation with extension officers is still needed.

## ET0: AgroMind (FAO-56 PM on NASA POWER) vs Open-Meteo FAO ET0 (ERA5)
Nyeri, 91 days (26 Aug – 24 Nov 2026): mean 3.52 vs 4.12 mm/day; bias −0.61, MAE 0.73, RMSE 0.92 mm/day.
The difference reflects different input reanalyses and grids. Irrigation recommendations use the Open-Meteo forecast
ET0 directly; NASA-based ET0 is used only for the "last 7 days" context, so the bias does not enter the recommended
amount. Unit test: FAO-56 Example 18 reproduced within ±0.15 mm/day.

## Not yet evaluated (models not trained)
* **Disease classifier** (`disease-mnv3-20261204`, deployed; ONNX sha256 `cceb22b5…41503047`): trained with
  `01_disease_detection.ipynb` on a Colab T4. PlantVillage maize/potato/tomato, 17 classes, 24,164 images split by
  photo id (copies of one photo kept together): 17,454 train / 3,087 validation / 3,623 test.

  | Held-out test set | Accuracy | Macro F1 | Weighted F1 | Macro precision | Macro recall |
  |---|---|---|---|---|---|
  | Baseline (frozen MobileNetV3 + linear head) | 0.907 | 0.896 | 0.907 | 0.901 | 0.896 |
  | Deployed (last blocks fine-tuned) | **0.992** | **0.988** | **0.992** | **0.988** | **0.989** |

  Independent check through the backend's own preprocessing (150 images per class): 99.5% overall; every class
  ≥ 99.3% except maize grey leaf spot at 94.0% (confused with northern leaf blight). These are lab photos on plain
  backgrounds: field accuracy is not established and will be lower. Field-image evaluation is still required.
  A first run was rejected: grouping by filename prefix put all maize common rust images in the test set (0% recall).
* **Yield regressor**: requires a county-season yield dataset (`03_crop_yield_prediction.ipynb`). Until then the
  labelled agronomic baseline is used and no accuracy is claimed.
* **Suitability vs GAEZ** and **IASDS vs separate-module baseline**: protocols in notebooks 05 and 08.
