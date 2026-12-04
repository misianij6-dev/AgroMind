# Architecture

```
Browser (React, TypeScript, Tailwind)
   │  HTTPS, JSON, Bearer JWT
   ▼
FastAPI  /api/v1
   ├── api/v1/*          routes: validation (Pydantic), auth and ownership checks
   ├── services/*        agronomic logic, one module per analysis
   │     planting · suitability · irrigation (+ et0) · yield_service · disease · decision · soil · reports · history
   ├── services/external external data with a two-level cache (memory → MongoDB) and graceful failure
   ├── ml/model_manager  checksum + allowlist verified, lazily loaded model artefacts
   └── database/mongo    MongoDB Atlas connection, indexes, crop seeding
        │
        ├── MongoDB Atlas  users, farms, soil_records, farm_crops, crops, predictions,
        │                  decision_reports, model_versions, external_cache, password_resets, service_events
        └── External       NASA POWER · Open-Meteo · ISRIC SoilGrids
```

## Key decisions

| Decision | Reason |
|---|---|
| MongoDB Atlas instead of PostgreSQL | Project owner's choice. Indexes and ownership filters replace relational constraints; one `predictions` collection with a `module` field serves history filtering by farm, crop, module and date. |
| Synchronous PyMongo in FastAPI threadpool | Simple, well-tested driver; FastAPI runs `def` endpoints in a threadpool so requests do not block each other. |
| Rule-based agronomy first, ML where data supports it | No validated Kenyan farm-level datasets are bundled. Documented agronomic methods give explainable baselines that trained models must beat (spec 6, 14). |
| Missing data never scored | Suitability and IASDS exclude missing factors and report completeness; IASDS refuses to score below 60% available weight (spec 7.2, FR-057). |
| Model trust allowlist | Joblib/pickle can execute code; artefacts load only if their SHA-256 is in the committed `trusted_models.json` (FR-071). |
| ONNX for the disease model | The server needs only `onnxruntime`, not PyTorch. |

## Ownership and security
* Passwords: Argon2 (pwdlib). Tokens: HS256 JWT, 12 h expiry, secret from environment.
* Every farm-scoped query includes `user_id`; another user's farm returns 404 (no existence leak). Tested.
* Password reset tokens are random, stored hashed, expire after 30 minutes, and the request endpoint gives the same
  answer whether or not an account exists.
* Uploads: type allowlist, 8 MB limit, decoded and re-encoded with Pillow (strips EXIF and payloads), random filenames.
* CORS restricted to configured origins. Logs redact connection strings, passwords and tokens.
* Production start-up refuses the default JWT secret.
