# Agronomic references and data sources

All values in `backend/app/services/crop_reference.py` are indicative references for rule-based baselines.

| Item | Source | Notes |
|---|---|---|
| Crop coefficients Kc (initial/mid/end) and stage lengths | Allen, R.G. et al. (1998) *Crop evapotranspiration*, FAO Irrigation and Drainage Paper 56, Tables 11–12 | Maize 0.30/1.20/0.60; dry beans 0.40/1.15/0.35; tomato 0.60/1.15/0.80; potato 0.50/1.15/0.75 |
| ET0 | FAO-56 Penman-Monteith (Eq. 6), Hargreaves fallback (Eq. 52) | Unit-tested against FAO-56 Example 18 (3.9 mm/day) |
| Total available water by texture | FAO-56 Table 19 (mid-range) | Used for readily available water = p × TAW |
| Temperature, pH and season-rainfall ranges | FAO ECOCROP; FAO Crop Water Information | Rounded, conservative trapezoids |
| Nutrient interpretation bands | Generic East-African soil-test guides | Total N g/kg, Olsen P mg/kg, exchangeable K mg/kg, organic C g/kg |
| Kenyan crop calendars | FAO GIEWS country brief / crop calendar | Long rains (Mar–May) and short rains (Oct–Dec) |
| Typical and attainable yields | FAOSTAT / KNBS order-of-magnitude values | Used only by the labelled yield baseline |
| Irrigation efficiency | FAO irrigation water management guides | Surface 60%, sprinkler 75%, drip 90% |

## External data services

| Service | Data | Licence | Limitation shown to users |
|---|---|---|---|
| NASA POWER (AG community) | Daily and monthly weather, ~0.5° grid | Public, attribution requested | ~50 km resolution; a few days' delay |
| Open-Meteo | 16-day forecast incl. FAO ET0 | CC BY 4.0 | Forecasts are not observations |
| ISRIC SoilGrids v2.0 | pH, N, SOC, clay, sand at 250 m | CC BY 4.0 | Modelled estimates, not field measurements; no P or K |
| PlantVillage | Leaf images (training only) | See dataset release | Lab images; field accuracy must be validated |

Retrieval date and source are stored with each cached response and shown with every result.
