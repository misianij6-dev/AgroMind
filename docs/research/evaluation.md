# Evaluation results (measured)

Only measured results are reported here (spec 14.1). Reproduce with
`backend/.venv/Scripts/python ml-training/evaluation/run_evaluations.py` (writes `ml-training/evaluation/results.json`).
Run date for the figures below: 4 December 2026 (disease) and 5 December 2026 (ET0, planting, yield model,
planting vs FAO zones, suitability vs county yields; reproduce with `tools/train_yield.py` and
`evaluation/evaluate_county_references.py` after building the datasets, see `ml-training/datasets/README.md`).

## Planting windows vs national crop calendar
12 Kenyan sites (Nakuru, Eldoret, Kitale, Nyeri, Meru, Embu, Machakos, Kisumu, Kakamega, Bungoma, Kisii, Narok)
× 4 crops = 48 cases; NASA POWER monthly data 2016–2025, rain-fed scoring. These sites were not used to choose the
v2 weights.

| Crop | Top-1 is a calendar month (v1 → **v2**) | Top-1 within ±1 month | Calendar month in top-2 windows |
|---|---|---|---|
| Maize | 50.0% → **75.0%** | 100% → **100%** | 91.7% → **100%** |
| Beans | 66.7% → **91.7%** | 91.7% → **91.7%** | 91.7% → **100%** |
| Tomatoes | 8.3% → **41.7%** | 66.7% → **75.0%** | 50.0% → **66.7%** |
| Potatoes | 33.3% → **66.7%** | 91.7% → **66.7%** | 91.7% → **100%** |
| **All** | 39.6% → **68.8%** | 87.5% → **83.3%** | 81.2% → **91.7%** |

v1 usually landed a month after the calendar; v2 adds an onset term (below). Potato misses under v2 are July–September
highland plantings, which the national calendar omits but the FAO zone calendar lists. Tomatoes agree least; Kenyan
tomato production is often irrigated and timed for markets, so a rain-fed score is a weak reference for it.

## ET0: AgroMind (FAO-56 PM on NASA POWER) vs Open-Meteo FAO ET0 (ERA5)
Nyeri, 91 days (27 Aug – 25 Nov 2026): mean 3.50 vs 4.11 mm/day; bias −0.61, MAE 0.74, RMSE 0.92 mm/day.
The difference reflects different input reanalyses and grids. Irrigation recommendations use the Open-Meteo forecast
ET0 directly; NASA-based ET0 is used only for the "last 7 days" context, so the bias does not enter the recommended
amount. Unit test: FAO-56 Example 18 reproduced within ±0.15 mm/day.

## Trained models and protocols still to run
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
* **Suitability vs GAEZ** and **IASDS vs separate-module baseline**: protocols in notebooks 05 and 08; not run yet.

## Yield regressor (deployed: `yield-20261205`)
Data: 5,270 county × season × crop records for Kenya, 1981–2024 (HarvestStat Africa v1.2, QC-flagged rows and the
top 0.5% per crop removed), 45 counties with soil data. Features are exactly those available in the app: crop, season
rainfall and temperature (NASA POWER), pH, nitrogen and organic carbon (SoilGrids 0–30 cm). Random forest
(200 trees, min. 10 samples per leaf), sha256 `4d9844d1…5a021a1a`.

| MAE, t/ha (MAE as % of mean yield) | Crop mean | Agronomic baseline (v1) | **Random forest** |
|---|---|---|---|
| Chronological test (2018–2024, n = 1,437) | 1.316 | 1.596 | **1.168** (R² 0.71) |
| Leave-county-out (5 folds, n = 5,270) | 1.211 | 1.582 | **1.130** (R² 0.62) |
| Test, maize | 63.0% | 113.6% | **46.5%** |
| Test, beans | 65.1% | 66.9% | 66.0% |
| Test, potatoes | 32.6% | 38.6% | **29.0%** |
| Test, tomatoes | 41.0% | 36.4% | 37.5% |

The model beat both references on both splits, which was the deployment rule. The largest gain is maize, where the
agronomic baseline overestimated typical yields by about a factor of two. For beans it is no better than the crop
mean: the soil and weather features carry little signal for bean yields at county level. Errors stay large (county
statistics are noisy), so ranges shown to users are the crop's test MAE %. Scope: the model learned typical county
yields under rain-fed smallholder management; the app applies the farm's fertiliser and seed choices with the
documented management index and keeps the agronomic baseline for irrigated fields.

## Planting windows vs FAO Crop Calendar (agro-ecological zones)
118 county × crop cases (32 counties; FAO sowing months of every zone in the county, union). NASA POWER 2015–2024.

| | Top-1 in FAO window (v1 → **v2**) | Top-1 within ±1 month | FAO month in top-2 windows | Chance (window/12) | "Always March" |
|---|---|---|---|---|---|
| Maize | 34.4% → **78.1%** | 90.6% → **100%** | 81.2% → **100%** | 42.7% | 100% |
| Beans | 21.4% → **50.0%** | 71.4% → **89.3%** | 53.6% → **71.4%** | 41.1% | 100% |
| Tomatoes | 25.0% → **56.2%** | 62.5% → **84.4%** | 56.2% → **75.0%** | 31.2% | 90.6% |
| Potatoes | 34.6% → **76.9%** | 88.5% → **100%** | 80.8% → **92.3%** | 44.2% | 100% |
| **All** | 28.8% → **65.3%** | 78.0% → **93.2%** | 67.8% → **84.7%** | 39.5% | 97.5% |

**v1 finding:** exact-month agreement was below chance. The method picked the month after the onset (November
instead of October, April or May instead of March) because its score rewarded collecting the most season rain and
never penalised late sowing, whereas Kenyan advice is to sow at the onset of the rains.

**v2 fix (`planting-window-rules-v2`):** an onset term, the share of years in which the previous month was below the
crop's establishment rainfall and the start month reached it. Score = 0.30 rain fit + 0.15 reliability + 0.25
temperature fit + 0.30 onset. The weights were chosen on half of the counties (alphabetical, every other one) and
checked on the other half: exact match 27.4% → 50.0%, within ±1 month 79.0% → 90.3%, top-2 71.0% → 75.8%. The 12
national-calendar sites above were also untouched by tuning. A fixed "always March" rule still matches the first
season more often, but it cannot give the second season or zone-specific timing, which the top-2 windows cover.

## Suitability score vs observed county yields
Spearman rank correlation between the app's suitability score (long-rains season, SoilGrids + NASA POWER at the
county centroid) and each county's median observed yield, 1981–2024.

| Crop | Counties | Spearman ρ | p |
|---|---|---|---|
| Maize | 45 | **0.48** | 0.001 |
| Tomatoes | 32 | 0.33 | 0.065 |
| Potatoes | 30 | 0.30 | 0.112 |
| Beans | 43 | −0.13 | 0.40 |

The score ranks maize counties meaningfully, tomatoes and potatoes weakly, and carries no information for beans.
Bean ranges in `crop_reference.py` (season rainfall 300–500 mm optimum) should be reviewed against these data.
