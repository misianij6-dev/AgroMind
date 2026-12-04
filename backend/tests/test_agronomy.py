from datetime import date

import pytest

from app.services.crop_reference import CROPS, rng, texture_from_fractions, trapezoid_score
from app.services.et0 import effective_rain, hargreaves, penman_monteith, sat_vp
from app.services.irrigation import kc_for, stage_from_planting
from app.services.planting import evaluate_months
from app.services.suitability import suitability_class
from tests.conftest import fake_monthly


def test_penman_monteith_matches_fao56_example_18():
    # FAO-56 Example 18 (Uccle, 6 July): ET0 = 3.9 mm/day
    es = (sat_vp(21.5) + sat_vp(12.3)) / 2
    rh_mean = 1.409 / es * 100  # reproduce the example's actual vapour pressure
    et0 = penman_monteith(21.5, 12.3, rh_mean, 2.078, 22.07, 50.8, 100, date(2026, 7, 6))
    assert et0 == pytest.approx(3.9, abs=0.15)


def test_hargreaves_reasonable_tropics():
    assert 3.0 < hargreaves(28, 15, -0.4, date(2026, 3, 1)) < 6.0


def test_effective_rain_rule():
    assert effective_rain(3) == 0
    assert effective_rain(10) == 8.0
    assert effective_rain(None) == 0


def test_trapezoid_score():
    r = rng(0, 10, 20, 30)
    assert trapezoid_score(15, r) == 100
    assert trapezoid_score(5, r) == 50
    assert trapezoid_score(25, r) == 50
    assert trapezoid_score(0, r) == 0 and trapezoid_score(31, r) == 0


@pytest.mark.parametrize("sand,clay,expected", [(90, 5, "sand"), (40, 20, "loam"), (30, 32, "clay loam"),
                                                (10, 60, "clay"), (65, 10, "sandy loam"), (20, 10, "silt loam")])
def test_texture_triangle(sand, clay, expected):
    assert texture_from_fractions(sand, clay) == expected


def test_growth_stage_and_kc():
    maize = CROPS["maize"]
    assert stage_from_planting(maize, date(2026, 1, 1), date(2026, 1, 10))[0] == "initial"
    assert stage_from_planting(maize, date(2026, 1, 1), date(2026, 3, 30))[0] == "mid"
    assert stage_from_planting(maize, date(2026, 1, 1), date(2026, 12, 1))[0] == "harvested"
    assert kc_for(maize, "mid") == 1.2
    assert 0.3 < kc_for(maize, "development", 45) < 1.2


def test_planting_prefers_rainy_season():
    months = evaluate_months(CROPS["maize"], fake_monthly(0, 0), irrigated=False)
    best = max(months, key=lambda m: m["score"])
    assert best["start_month"] in (3, 4, 10, 11)
    dry = next(m for m in months if m["start_month"] == 7)
    assert dry["score"] < best["score"]


def test_planting_sows_at_onset_not_after():
    """v2: a long-rains onset in March must win over April, which v1 preferred because it collects more rain."""
    rain = {1: 20, 2: 25, 3: 110, 4: 220, 5: 160, 6: 60, 7: 40, 8: 35, 9: 30, 10: 30, 11: 30, 12: 25}
    recs = [{"year": y, "month": m, "rain_mm": rain[m], "t_mean_c": 21.0} for y in range(2015, 2025) for m in range(1, 13)]
    months = {w["start_month"]: w for w in evaluate_months(CROPS["maize"], {"records": recs}, irrigated=False)}
    assert months[3]["onset_share"] == 1.0 and months[4]["onset_share"] == 0.0
    assert max(months.values(), key=lambda w: w["score"])["start_month"] == 3


def test_suitability_classes():
    assert suitability_class(85)["code"] == "S1"
    assert suitability_class(65)["code"] == "S2"
    assert suitability_class(45)["code"] == "S3"
    assert suitability_class(10)["code"] == "N"
