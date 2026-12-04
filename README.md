# AgroMind: Intelligent Agricultural Decision Support System

AgroMind is a web application that helps farmers plan and manage maize, beans, tomatoes and potatoes. For each farm it
combines rainfall and temperature history, weather forecasts, soil information and crop requirements, and gives:

| Module | What it answers | Method |
|---|---|---|
| Planting advisor | Which month should I plant? | 10 years of NASA POWER monthly weather scored against crop needs; compared with the Kenyan crop calendar |
| Soil & weather | How well does my soil and climate suit this crop? | Documented crop ranges, FAO suitability classes S1/S2/S3/N |
| Irrigation advisor | How much water should I apply this week? | FAO-56 water balance (ETc = Kc × ET0) with the 7-day forecast |
| Yield predictor | What harvest can I expect? | Trained model when deployed; otherwise a clearly labelled agronomic baseline |
| Crop disease | What might this leaf disease be? | Image classifier (MobileNetV3, PlantVillage) once trained and deployed |
| Intelligence Centre | Putting it together, how good is this crop here, and why? | IASDS integrated score with weights, conflicts and missing data shown |

**Live:** web app https://agromind-web.onrender.com (landing page for visitors, the app after sign-in) · API docs https://agromind-api-de8d.onrender.com/docs
(free Render plan: the API sleeps when idle, so the first request after a while can take about a minute).

Results are decision support, not guarantees. The system says when data is missing, stale or estimated, and never
treats missing information as favourable.

The full requirements are in [AgroMind_Requirements.md](AgroMind_Requirements.md).

## Repository layout

```
backend/        FastAPI API (Python), MongoDB Atlas, agronomic services, model manager, tests
frontend/       React + TypeScript + Tailwind web app (Vite), tests
ml-training/    Google Colab notebooks, evaluation scripts and results
docs/           Architecture, API, research notes, evaluation, privacy
render.yaml     One-click deployment (API + web) on Render
```

## Run locally

Prerequisites: Python 3.12+, Node.js 20+, a MongoDB Atlas cluster (or local MongoDB).

```bash
# 1. Backend
cd backend
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env              # then set MONGODB_URI and JWT_SECRET
uvicorn app.main:app --reload     # http://localhost:8000/docs

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

Register an account; any email listed in `ADMIN_EMAILS` becomes an administrator.

## Tests

```bash
cd backend && python -m pytest -q        # 46 tests: auth, ownership, modules, FAO-56 check, model trust
cd frontend && npm test                  # 10 tests: API client, accessibility of scores, provenance, forms, landing
cd frontend && npm run build             # type-check and production build
```

Backend tests use an in-memory MongoDB (mongomock) and stubbed weather/soil services, so they need no network.

## Deploy

The repository deploys to [Render](https://render.com) from GitHub using `render.yaml`:

1. Push this repository to GitHub.
2. In Render: **New → Blueprint**, select the repository.
3. Enter the requested values:
   - `MONGODB_URI`: your Atlas connection string
   - `CORS_ORIGINS` and `FRONTEND_URL`: the web app URL, e.g. `https://agromind-web.onrender.com`
   - `VITE_API_URL`: the API URL, e.g. `https://agromind-api.onrender.com`
4. In MongoDB Atlas → **Network Access**, allow connections from Render (Render's outbound IPs, or 0.0.0.0/0 with a
   strong database password).
5. Put the API in the region closest to your Atlas cluster; each database round trip adds latency.

Uploaded leaf images are stored on the API container's disk, which is temporary on Render's free plan. Use a persistent
disk or object storage for production.

## Machine-learning models

Training runs in Google Colab (`ml-training/notebooks`). Trained artefacts are not committed. See
[backend/model_artifacts/README.md](backend/model_artifacts/README.md) for how a model is reviewed, allowlisted by its
SHA-256 hash and deployed. Measured evaluation results are in [docs/research/evaluation.md](docs/research/evaluation.md).

## Data sources

NASA POWER (weather history), Open-Meteo (forecast, CC BY 4.0), ISRIC SoilGrids (soil estimates, CC BY 4.0),
FAO GIEWS crop calendars, FAO-56 crop coefficients, PlantVillage (disease images). Details and limitations are in
[docs/research/agronomic_references.md](docs/research/agronomic_references.md).
