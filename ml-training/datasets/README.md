# Datasets

Large datasets are not committed. Each one below is rebuilt from source by a script in `ml-training/preprocessing/`.
Downloads and API responses are cached in `datasets/raw/` (gitignored), so reruns are fast and offline.

| File | Built by | Sources | Licence | Used by |
|---|---|---|---|---|
| `kenya_county_yields.csv` | `build_yield_dataset.py` | HarvestStat Africa v1.2 county yields; NASA POWER monthly weather; ISRIC SoilGrids v2.0 | CC0 / MIT (HarvestStat); NASA POWER open with attribution; SoilGrids CC BY 4.0 | Notebook 03, `tools/train_yield.py` |
| `kenya_planting_reference.csv` | `build_planting_reference.py` | FAO Crop Calendar, Kenya agro-ecological zones | FAO terms of use (attribution) | Notebook 02, `evaluation/evaluate_county_references.py` |
| `PlantVillage-Dataset/` | git clone (notebook 01) | PlantVillage (Hughes & Salathé 2015) | CC BY-SA 4.0 | Notebook 01 |

## kenya_county_yields.csv

One row per county × season × crop × year, Kenya 1981–2024, for maize, beans (mixed), potatoes and tomatoes.

* **Yield** (`yield_t_ha`): HarvestStat Africa v1.2 (Lee et al. 2025, *Scientific Data*, doi:10.1038/s41597-025-05001-z),
  harmonised from FEWS NET and Kenya Ministry of Agriculture county statistics. Rows with a QC flag (outlier or low
  variance) are dropped.
* **Weather**: NASA POWER `PRECTOTCORR` and `T2M` at the county centroid. `rainfall` is the season total (mm) and
  `temperature` the season mean (°C), over `ceil(season_days / 30.4)` months, the same window the app uses. Seasons
  start in March (long rains and annual totals) or October (short rains).
* **Soil**: SoilGrids 0–30 cm thickness-weighted means at the centroid, converted to the app's units (pH, N g/kg,
  organic carbon g/kg, clay and sand %).
* **Centroids**: area-weighted centroids of the HarvestStat county boundaries (`hvstat_africa_boundary_v1.2.gpkg`).

Limitations: county averages, not farm yields. One centroid stands for a whole county. Management (fertiliser, seed)
is not recorded per county-year.

## kenya_planting_reference.csv

One row per county × crop: the union of FAO sowing months over every agro-ecological zone the FAO calendar places in
that county (old district names are mapped to the 47 counties). Counties spanning many zones get wide windows, so
evaluations report the chance rate alongside agreement.
