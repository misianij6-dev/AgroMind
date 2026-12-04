# ML training (Google Colab)

| Notebook | Purpose |
|---|---|
| `01_disease_detection.ipynb` | MobileNetV3 transfer learning on PlantVillage (maize, potato, tomato); exports ONNX + metadata |
| `02_planting_recommendation.ipynb` | Evaluates planting windows against crop calendars |
| `03_crop_yield_prediction.ipynb` | RF / XGBoost yield regression with chronological split (needs yield dataset) |
| `04_irrigation_recommendation.ipynb` | Validates FAO-56 ET0 |
| `05_soil_weather_suitability.ipynb` | Suitability vs GAEZ reference |
| `06_data_preprocessing.ipynb` | Documented fetchers for NASA POWER and SoilGrids |
| `07_model_comparison.ipynb` | Summary table of deployed model metrics |
| `08_integrated_decision_engine.ipynb` | IASDS weight sensitivity and user-study protocol |

Open a notebook in Colab (File → Upload notebook, or from GitHub), select a GPU runtime for 01, and run all cells.
Notebooks that import `app.services` expect the repository checked out (`!git clone <repo>` then `%cd`).

Notebooks are generated from `tools/build_notebooks.py`; edit that file and rerun it to keep them consistent.
`evaluation/run_evaluations.py` reproduces the results in `docs/research/evaluation.md`.
