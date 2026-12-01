"""
Unit Test Suite for Aswenna AI Agent Tool Layer (agent/tests/test_tools.py)
==========================================================================
Tests all 5 tools, edge cases, error objects, and name normalization.
"""

import sys
from pathlib import Path
import pytest

# Ensure workspace root is in sys.path
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from agent.tools import (
    predict_cost,
    forecast_price,
    get_crop_calendar,
    estimate_logistics,
    compute_profit,
    normalize_crop,
    normalize_district,
    normalize_season,
    normalize_zone,
    to_cost_crop,
    to_price_vegetable,
    to_calendar_crop,
    get_all_tool_schemas,
)

# =============================================================================
# 1. TEST NAME NORMALIZATION
# =============================================================================

class TestNormalizer:
    def test_crop_english_normalization(self):
        assert normalize_crop("tomato") == "Tomato"
        assert normalize_crop("Carrot") == "Carrot"
        assert normalize_crop("green chillies") == "Green Chilli"
        assert normalize_crop("pole beans") == "Pole Bean"
        assert normalize_crop("b.onions local") == "Big Onion"

    def test_crop_sinhala_normalization(self):
        assert normalize_crop("තක්කාලි") == "Tomato"
        assert normalize_crop("කැරට්") == "Carrot"
        assert normalize_crop("වම්බටු") == "Brinjal"
        assert normalize_crop("අමු මිරිස්") == "Green Chilli"
        assert normalize_crop("බෝංචි") == "Pole Bean"
        assert normalize_crop("අල") == "Potato"
        assert normalize_crop("වී") == "Paddy"

    def test_crop_transliterations(self):
        assert normalize_crop("thakkali") == "Tomato"
        assert normalize_crop("wambatu") == "Brinjal"
        assert normalize_crop("karavila") == "Bitter Gourd"
        assert normalize_crop("vattakka") == "Pumpkin"
        assert normalize_crop("bonchi") == "Pole Bean"
        assert normalize_crop("loku lunu") == "Big Onion"

    def test_cross_module_crop_mapping(self):
        # Cost Model
        assert to_cost_crop("Tomato") == "Tomato"
        assert to_cost_crop("thakkali") == "Tomato"
        assert to_cost_crop("Beetroot") is None  # excluded from cost model

        # Price Model
        assert to_price_vegetable("Tomato") == "Tomato No1."
        assert to_price_vegetable("Capsicum") == "Cap Chillies"
        assert to_price_vegetable("Black Gram") is None  # no retail price series
        assert to_price_vegetable("Paddy") is None       # farm-gate paddy has no retail series

        # Calendar Model
        assert to_calendar_crop("Chilli") == "Chilli"
        assert to_calendar_crop("Kurakkan") == "Finger Millet"
        assert to_calendar_crop("Gingelly") == "Sesame"
        assert to_calendar_crop("Tomato") is None        # no calendar poster

    def test_district_normalization(self):
        assert normalize_district("badulla") == "Badulla"
        assert normalize_district("nuwaraeliya") == "Nuwara Eliya"
        assert normalize_district("nuwara-eliya") == "Nuwara Eliya"
        assert normalize_district("rathnapura") == "Ratnapura"
        assert normalize_district("hambanthota") == "Hambantota"
        assert normalize_district("මහනුවර") == "Kandy"
        assert normalize_district("අනුරාධපුරය") == "Anuradhapura"
        assert normalize_district("Atlantis") is None

    def test_season_normalization(self):
        assert normalize_season("maha") == "Maha"
        assert normalize_season("MAHA") == "Maha"
        assert normalize_season("මහ") == "Maha"
        assert normalize_season("yala") == "Yala"
        assert normalize_season("යල") == "Yala"
        assert normalize_season("summer") is None

    def test_zone_normalization(self):
        assert normalize_zone("dry") == "dry"
        assert normalize_zone("dry zone") == "dry"
        assert normalize_zone("වියළි") == "dry"
        assert normalize_zone("intermediate") == "intermediate"
        assert normalize_zone("wet") == "wet"
        assert normalize_zone("arctic") is None


# =============================================================================
# 2. TEST PREDICT_COST TOOL
# =============================================================================

class TestPredictCost:
    def test_valid_cost_prediction_standard(self):
        res = predict_cost(crop="Potato", district="Nuwara Eliya", season="Maha", area_acres=1.0)
        assert res["status"] == "success"
        assert res["crop"] == "Potato"
        assert res["district"] == "Nuwara Eliya"
        assert res["season"] == "Maha"
        assert res["area_acres"] == 1.0
        assert res["total_cost_lkr"] > 0
        assert res["cost_per_acre_lkr"] > 0
        assert res["lower_range_lkr"] > 0
        assert res["upper_range_lkr"] > res["lower_range_lkr"]
        assert "LKR" in res["units"]["total_cost"]
        assert "DOA" in res["source"]
        # Breakdown check
        comp = res["cost_components"]
        assert comp["labour_lkr"] > 0
        assert comp["material_lkr"] > 0
        assert comp["machinery_lkr"] > 0
        # Drivers check
        assert len(res["top_drivers"]) > 0

    def test_cost_prediction_area_scaling(self):
        res_1ac = predict_cost(crop="Potato", district="Nuwara Eliya", season="Maha", area_acres=1.0)
        res_3ac = predict_cost(crop="Potato", district="Nuwara Eliya", season="Maha", area_acres=3.0)
        assert res_1ac["status"] == "success"
        assert res_3ac["status"] == "success"
        assert round(res_3ac["total_cost_lkr"], -1) == round(res_1ac["total_cost_lkr"] * 3.0, -1)

    def test_cost_prediction_sinhala_input(self):
        res = predict_cost(crop="තක්කාලි", district="බදුල්ල", season="මහ", area_acres=0.5)
        assert res["status"] == "success"
        assert res["crop"] == "Tomato"
        assert res["district"] == "Badulla"
        assert res["season"] == "Maha"
        assert res["area_acres"] == 0.5
        assert res["total_cost_lkr"] > 0

    def test_unsupported_crop_district_combination(self):
        # Potato is only surveyed in Nuwara Eliya and Badulla. Hambantota has no survey data!
        res = predict_cost(crop="Potato", district="Hambantota", season="Maha")
        assert res["status"] == "error"
        assert res["error_code"] == "UNSUPPORTED_COMBINATION"
        assert "no empirical field survey data" in res["message"]
        assert "Badulla" in str(res["details"]["supported_districts"])
        assert "Nuwara Eliya" in str(res["details"]["supported_districts"])

    def test_unsupported_crop(self):
        res = predict_cost(crop="Dragon Fruit", district="Gampaha", season="Maha")
        assert res["status"] == "error"
        assert res["error_code"] == "UNSUPPORTED_CROP"

    def test_invalid_area(self):
        res = predict_cost(crop="Tomato", district="Badulla", season="Maha", area_acres=-2.0)
        assert res["status"] == "error"
        assert res["error_code"] == "VALIDATION_ERROR"


# =============================================================================
# 3. TEST FORECAST_PRICE TOOL
# =============================================================================

class TestForecastPrice:
    def test_valid_price_forecast_month_int(self):
        res = forecast_price(crop="Tomato", harvest_month=9)
        assert res["status"] == "success"
        assert res["commodity_name"] == "Tomato No1."
        assert res["horizon_weeks"] == 4
        assert res["point_estimate_lkr"] > 0
        assert res["lower_range_lkr"] > 0
        assert res["upper_range_lkr"] > res["lower_range_lkr"]
        assert "LKR" in res["unit"]
        assert "Forecasting Pipeline" in res["source"]

    def test_valid_price_forecast_explicit_horizon(self):
        res = forecast_price(crop="Carrot", harvest_month=10, horizon_weeks=8)
        assert res["status"] == "success"
        assert res["commodity_name"] == "Carrot"
        assert res["horizon_weeks"] == 8
        assert res["point_estimate_lkr"] > 0

    def test_price_forecast_sinhala_input(self):
        res = forecast_price(crop="වම්බටු", harvest_month=9)
        assert res["status"] == "success"
        assert res["commodity_name"] == "Brinjal"
        assert res["point_estimate_lkr"] > 0

    def test_price_forecast_with_district_note(self):
        res = forecast_price(crop="Tomato", harvest_month=9, district="Kandy")
        assert res["status"] == "success"
        assert res["district_note"] is not None
        assert "national retail benchmarks" in res["district_note"]

    def test_crop_without_price_model(self):
        # Black Gram, Kurakkan, and Paddy have no weekly retail series
        res = forecast_price(crop="Black Gram", harvest_month=9)
        assert res["status"] == "error"
        assert res["error_code"] == "NO_PRICE_MODEL_FOR_CROP"

    def test_out_of_range_horizon(self):
        # 6 months out (e.g. Month 2 next year) exceeds 12-week model maximum
        res = forecast_price(crop="Tomato", harvest_month=2)
        assert res["status"] == "error"
        assert res["error_code"] == "INVALID_HORIZON"
        assert "exceeds" in res["message"]


# =============================================================================
# 4. TEST GET_CROP_CALENDAR TOOL
# =============================================================================

class TestGetCropCalendar:
    def test_valid_paddy_wet_zone(self):
        res = get_crop_calendar(crop="Paddy", zone="wet")
        assert res["status"] == "success"
        assert res["app_crop"] == "Paddy"
        assert res["zone"] == "wet"
        assert len(res["scenarios"]) > 0
        assert len(res["recommended_varieties"]) > 0
        assert "Department of Agriculture" in res["source"]

    def test_valid_big_onion_dry_zone(self):
        res = get_crop_calendar(crop="Big Onion", zone="dry")
        assert res["status"] == "success"
        assert res["app_crop"] == "Big Onion"
        assert res["zone"] == "dry"
        assert len(res["scenarios"]) > 0

    def test_strict_zone_policy_no_fallback(self):
        # Big Onion only has Dry and Intermediate calendars. Wet zone MUST error out.
        res = get_crop_calendar(crop="Big Onion", zone="wet")
        assert res["status"] == "error"
        assert res["error_code"] == "NO_CALENDAR_FOR_ZONE"
        assert "NEVER falls back" in res["message"]
        assert "dry" in res["details"]["available_zones"]
        assert "intermediate" in res["details"]["available_zones"]

    def test_crop_without_calendar_poster(self):
        # Commercial vegetables (Tomato, Carrot, Cabbage) have no calendar posters in DOA archive
        res = get_crop_calendar(crop="Tomato", zone="intermediate")
        assert res["status"] == "error"
        assert res["error_code"] == "NO_CALENDAR_FOR_CROP"
        assert "No Department of Agriculture (DOA) crop calendar exists" in res["message"]

    def test_invalid_zone(self):
        res = get_crop_calendar(crop="Paddy", zone="tundra")
        assert res["status"] == "error"
        assert res["error_code"] == "INVALID_ZONE"


# =============================================================================
# 5. TEST ESTIMATE_LOGISTICS TOOL
# =============================================================================

class TestEstimateLogistics:
    def test_valid_logistics_standard(self):
        res = estimate_logistics(
            harvest_kg=5000.0,
            farm_district="Badulla",
            target_economic_centre="Keppetipola Economic Centre"
        )
        assert res["status"] == "success"
        assert res["farm_district"] == "Badulla"
        assert "Keppetipola" in res["target_economic_centre"]
        assert res["trips_required"] == 5  # 5,000 kg / 1,000 kg payload = 5 trips
        assert res["one_way_distance_km"] == 22.0
        assert res["round_trip_distance_km"] == 44.0
        assert res["total_distance_traveled_km"] == 220.0
        assert res["fuel_litres_consumed"] > 0
        assert res["total_logistics_cost_lkr"] > 0
        assert res["logistics_cost_per_kg_lkr"] > 0
        assert res["breakdown"]["fuel_cost_lkr"] > 0
        assert res["breakdown"]["vehicle_wear_lkr"] > 0
        assert res["breakdown"]["market_gate_fees_lkr"] == 3000.0  # 5 * 600

    def test_logistics_vehicle_comparison(self):
        # 8,000 kg with 1-ton DIMO Batta vs 8-ton Shared Lorry
        res_batta = estimate_logistics(harvest_kg=8000.0, farm_district="Matale", vehicle_type="dimo_batta_ht2")
        res_lorry = estimate_logistics(harvest_kg=8000.0, farm_district="Matale", vehicle_type="shared_lorry")
        assert res_batta["trips_required"] == 8
        assert res_lorry["trips_required"] == 1
        assert res_lorry["total_distance_traveled_km"] < res_batta["total_distance_traveled_km"]

    def test_invalid_harvest_weight(self):
        res = estimate_logistics(harvest_kg=-50.0, farm_district="Badulla")
        assert res["status"] == "error"
        assert res["error_code"] == "VALIDATION_ERROR"

    def test_unknown_district(self):
        res = estimate_logistics(harvest_kg=1000.0, farm_district="Gotham")
        assert res["status"] == "error"
        assert res["error_code"] == "UNKNOWN_DISTRICT"


# =============================================================================
# 6. TEST COMPUTE_PROFIT TOOL
# =============================================================================

class TestComputeProfit:
    def test_profit_simple_floats(self):
        # Cost = 300,000 LKR, Price = 200 LKR/kg, Yield = 3,000 kg
        res = compute_profit(cost=300000.0, price=200.0, yield_kg=3000.0, post_harvest_loss_pct=0.0)
        assert res["status"] == "success"
        assert res["gross_revenue_lkr"] == 600000.0
        assert res["total_expenditure_lkr"] == 300000.0
        assert res["net_profit_lkr"] == 300000.0
        assert res["profit_margin_pct"] == 50.0
        assert res["break_even_price_lkr_per_kg"] == 100.0
        assert res["break_even_yield_kg"] == 1500.0

    def test_profit_with_post_harvest_loss_and_logistics(self):
        # 10% loss on 4000 kg -> 3600 kg marketable
        res = compute_profit(
            cost=200000.0,
            price=150.0,
            yield_kg=4000.0,
            post_harvest_loss_pct=10.0,
            logistics_cost=20000.0
        )
        assert res["status"] == "success"
        assert res["marketable_yield_kg"] == 3600.0
        assert res["post_harvest_loss_kg"] == 400.0
        assert res["gross_revenue_lkr"] == 540000.0  # 3600 * 150
        assert res["total_expenditure_lkr"] == 220000.0  # 200000 + 20000
        assert res["net_profit_lkr"] == 320000.0

    def test_profit_pipeline_piping_with_uncertainty(self):
        # Call predict_cost and forecast_price and pipe directly into compute_profit
        cost_res = predict_cost(crop="Tomato", district="Badulla", season="Maha", area_acres=1.0)
        price_res = forecast_price(crop="Tomato", harvest_month=9)
        log_res = estimate_logistics(harvest_kg=7000.0, farm_district="Badulla", target_economic_centre="Keppetipola Economic Centre")

        profit_res = compute_profit(
            cost=cost_res,
            price=price_res,
            yield_kg=7000.0,
            post_harvest_loss_pct=8.0,
            logistics_cost=log_res
        )

        assert profit_res["status"] == "success"
        assert profit_res["net_profit_lkr"] is not None
        assert profit_res["lower_range_lkr"] is not None
        assert profit_res["upper_range_lkr"] is not None
        assert profit_res["upper_range_lkr"] > profit_res["lower_range_lkr"]
        assert profit_res["break_even_price_lkr_per_kg"] > 0

    def test_invalid_negative_cost(self):
        res = compute_profit(cost=-1000.0, price=200.0, yield_kg=1000.0)
        assert res["status"] == "error"
        assert res["error_code"] == "INVALID_COST"


# =============================================================================
# 7. TEST LLM JSON SCHEMAS
# =============================================================================

class TestToolSchemas:
    def test_schemas_presence_and_structure(self):
        schemas = get_all_tool_schemas()
        assert len(schemas) == 5
        names = [s["name"] for s in schemas]
        assert "predict_cost" in names
        assert "forecast_price" in names
        assert "get_crop_calendar" in names
        assert "estimate_logistics" in names
        assert "compute_profit" in names

        for s in schemas:
            assert "description" in s
            assert "parameters" in s
            assert s["parameters"]["type"] == "object"
            assert "properties" in s["parameters"]
            assert len(s["parameters"]["required"]) > 0
