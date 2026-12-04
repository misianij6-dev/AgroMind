# API

Interactive OpenAPI documentation is served by the backend at `/docs` (Swagger UI) and `/redoc`; the schema is at
`/openapi.json`. All routes are under `/api/v1`. Protected routes need `Authorization: Bearer <token>`.

| Method | Path | Purpose |
|---|---|---|
| POST | /auth/register, /auth/login, /auth/logout | Accounts |
| POST | /auth/password-reset/request, /auth/password-reset/confirm | Password reset |
| GET/PUT | /users/me · POST /users/me/password | Profile |
| POST/GET | /farms · GET/PUT/DELETE /farms/{id} | Farms (DELETE archives) |
| POST/GET | /farms/{id}/soil · DELETE /farms/{id}/soil/{record} | Soil records with provenance |
| POST/GET | /farms/{id}/crops · PUT /farms/{id}/crops/{crop} | Crops on a farm |
| GET | /crops · /crops/{key}/reference · PUT /crops/{key} (admin) | Crop catalogue |
| POST | /disease/predict (multipart: image, crop?, farm_id?) | Disease classification |
| POST | /planting/recommend | Planting windows |
| POST | /suitability/evaluate | Soil & weather suitability |
| POST | /yield/predict | Yield estimate |
| POST | /irrigation/recommend | Irrigation amount and schedule |
| POST | /soil/analyse | Soil interpretation |
| POST | /decision/analyse (`compare_all` for all crops) | Integrated IASDS analysis |
| GET | /weather/{farm_id} | Observed, forecast and climatology |
| GET | /predictions/history · /predictions/{id} | History with filters |
| GET | /reports/{farm_id}?format=json\|html | Farm report |
| GET | /dashboard | Dashboard summary |
| GET | /admin/models · /admin/health · /admin/users | Administration |
| GET | /health | Service health |

Every analysis response includes `method_version` (or `algorithm_version`), `warnings`, `missing_data`,
`data_sources` (with `data_type`: observed / forecast / external_estimate / laboratory / user_entered) and, where
relevant, `limitations`. External-service failures return HTTP 503 with a plain-language message.
