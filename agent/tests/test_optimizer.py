"""
Unit Tests for Aswenna Cost-Optimization Agent (agent/tests/test_optimizer.py)
=============================================================================
Tests:
1. Scenario enumeration from coc_model_ready.csv (137 combos), candidate sets, and disclaimers.
2. Irrigation levers: Unspecified treated as own category, dual comparison only where both observed.
3. Cost reporting: economic cost, cash cost using empirical cash-to-economic ratio, extrapolated_year.
4. Yield sampling from empirical group observations and low_sample (N < 8) flagging.
5. Tier A revenue: retail x farm share (sampling per-row ratios, reporting N and flagging N < 10),
   price source taxonomy, stale_price flags, revenue_basis = 'farm_gate_adjusted'.
6. Tier B revenue: median Price_of_Produce from recent 3 survey years, fewer_than_3_years flag,
   revenue_basis = 'historical_farm_gate_median'.
7. Monte Carlo (N=5000, fixed seed) reproducibility and percentile ordering.
8. Planting timing: Green Chilli links calendar & variety maturity; others return NO_CALENDAR.
9. Harvest-month price seasonality for 9 Tier A crops labeled 'historical_seasonality'.
10. benchmark_cost(crop, district, season, reported_cost): below / inside / above.
11. Explicit not_supported list for fertilizer reduction, district change for price, and planting weeks.
12. Zero LLM calls verification and output traceability.
"""

import pytest
from pathlib import Path
import pandas as pd
import numpy as np

from agent.optimizer import (
    optimize_cropping_plan,
    benchmark_cost,
    benchmark_farmer_cost,
    get_tier_a_price_seasonality,
    enumerate_scenarios,
    resolve_harvest_window,
    simulate_margin_uncertainty,
    NOT_SUPPORTED_LEVERS
)
from agent.tools.cost_tool import predict_cost
from agent.tools.price_tool import forecast_price
from agent.optimizer.scenarios import _REPO, TIER_A_CROPS, FARM_SHARE_OF_RETAIL, TIER_A_SAMPLE_COUNTS
from agent.optimizer.config import PROFIT_DISPLAY_TIER_A, TIER_A_SCENARIO_VALIDATION_NOTE


# =============================================================================
# 1. SCENARIOS, CANDIDATE SETS & IRRIGATION LEVERS
# =============================================================================

class TestScenarioEnumerationAndLevers:
    def test_observed_combos_count(self):
        """coc_model_ready.csv contains exactly 137 unique (Crop, District, Season, Irrigation_Type) combos."""
        combos = _REPO.observed_combinations
        assert len(combos) == 137

    def test_unsupported_crop_district_combo_skipped(self):
        """Tomato has no observed field survey history in Ampara, must be skipped with explicit reason."""
        valid, skipped, candidate_meta = enumerate_scenarios(district="Ampara", season="Maha", crops=["Tomato", "Cowpea"])
        valid_crops = [s.crop for s in valid]
        assert "Cowpea" in valid_crops
        assert "Tomato" not in valid_crops

        skipped_reasons = [sk.reason for sk in skipped if sk.crop == "Tomato"]
        assert len(skipped_reasons) > 0
        assert "no empirical field survey history" in skipped_reasons[0]

    def test_district_candidate_set_and_disclaimer(self):
        """Given a district, candidate set defaults to observed crops, with explicit disclaimer."""
        valid, skipped, candidate_meta = enumerate_scenarios(district="Badulla", season="Maha")
        assert "candidate_crops" in candidate_meta
        assert "Tomato" in candidate_meta["candidate_crops"]
        assert "Capsicum" in candidate_meta["candidate_crops"]
        assert "Bitter Gourd" not in candidate_meta["candidate_crops"]  # Bitter Gourd is observed in Hambantota
        assert "not observed" in candidate_meta["suitability_disclaimer"].lower()
        assert "not necessarily mean" in candidate_meta["suitability_disclaimer"].lower()

    def test_unspecified_irrigation_never_presented_as_lever(self):
        """'Unspecified' irrigation is treated as its own observational category, never as a lever."""
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Capsicum"])
        # Find Unspecified Capsicum in Badulla Maha across evaluated scenarios (partitioned into not_rankable)
        all_sc = res["ranked"] + res["not_rankable"]
        unspec_sc = [s for s in all_sc if s["irrigation_type"] == "Unspecified"][0]
        assert "NONE:" in unspec_sc["irrigation_lever"]["status"]
        assert "observational survey category" in unspec_sc["irrigation_lever"]["status"]
        assert unspec_sc["irrigation_lever"]["counterpart_available"] is False

    def test_dual_irrigation_comparison_only_where_both_observed(self):
        """Compare Irrigated vs Rainfed only where both were observed for the same crop/district/season."""
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Capsicum"])
        # Capsicum in Badulla Maha has BOTH Irrigated and Rainfed observed
        irrigated_sc = [s for s in res["ranked_scenarios"] if s["irrigation_type"] == "Irrigated"][0]
        assert irrigated_sc["irrigation_lever"]["counterpart_available"] is True
        assert irrigated_sc["irrigation_lever"]["comparison"]["counterpart_regime"] == "Rainfed"
        assert irrigated_sc["irrigation_lever"]["comparison"]["yield_difference_kg_ac"] is not None

        # Compare with Cabbage in Nuwara Eliya where only Irrigated & Unspecified exist (no Rainfed)
        res_cabbage = optimize_cropping_plan(district="Nuwara Eliya", season="Maha", crops=["Cabbage"])
        cabbage_irr = [s for s in res_cabbage["ranked_scenarios"] if s["irrigation_type"] == "Irrigated"][0]
        assert cabbage_irr["irrigation_lever"]["counterpart_available"] is False


# =============================================================================
# 2. COST ACCOUNTING: ECONOMIC COST VS. CASH COST
# =============================================================================

class TestCostAccounting:
    def test_economic_and_cash_cost_reported(self):
        """States both economic cost (including imputed) and cash cost using median ratio."""
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc = res["ranked_scenarios"][0]
        cost_info = sc["predicted_cost"]

        assert "economic_cost" in cost_info
        assert "cash_cost" in cost_info
        assert cost_info["year_start"] == 2026
        assert sc["flags"]["extrapolated_year"] is True
        assert cost_info["configured_usd_lkr_rate"] == 300.73
        assert "NaN" in str(cost_info["prior_season_cost"])

        # Check cash ratio calculation
        econ_total = cost_info["economic_cost"]["total_lkr"]
        cash_total = cost_info["cash_cost"]["total_lkr"]
        cash_ratio = cost_info["cash_cost"]["cash_to_economic_ratio"]
        assert cash_ratio == pytest.approx(0.5876, abs=0.01)  # Tomato cash ratio ~0.5876
        assert cash_total == pytest.approx(round(econ_total * cash_ratio, 2), abs=1.0)


# =============================================================================
# 3. YIELD SAMPLING & LOW SAMPLE FLAGS
# =============================================================================

class TestYieldSampling:
    def test_low_sample_flag_when_yield_n_less_than_8(self):
        """Flags low_sample if group yield N < 8."""
        # Capsicum in Badulla Maha has N=7 (< 8)
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Capsicum"])
        sc = [s for s in res["ranked_scenarios"] if s["irrigation_type"] == "Irrigated"][0]
        assert sc["yield"]["low_sample"] is True
        assert sc["flags"]["low_sample"] is True

        # Tomato in Badulla Maha has N=11 (>= 8)
        res_tom = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        tom_sc = [s for s in res_tom["ranked_scenarios"] if s["irrigation_type"] == "Irrigated"][0]
        assert tom_sc["yield"]["low_sample"] is False

    def test_no_yield_combo_marked_not_computable(self):
        """Combos with no survey yield rows are marked profit 'not computable' and never estimated."""
        res = optimize_cropping_plan(district="Mahaweli System H", season="Yala", crops=["Paddy"], irrigation_type="Unspecified")
        sc = (res["ranked"] or res["not_rankable"])[0]
        assert sc["yield"]["status"] == "no_observed_yield"
        assert sc["gross_margin"]["margin_status"] == "not_computable"
        assert sc["revenue"] is None


# =============================================================================
# 4. REVENUE TAXONOMY: TIER A VS. TIER B
# =============================================================================

class TestRevenueTaxonomy:
    def test_tier_a_farm_gate_adjusted_and_share_sampling(self):
        """Tier A crops use retail x farm share, sampling per-row ratios, reporting N and flagging N < 10."""
        # Pumpkin has N=5 rows in joined_cost_price.csv (< 10)
        res_p = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Pumpkin"])
        p_sc = (res_p["ranked"] or res_p["not_rankable"])[0]
        assert p_sc["tier"] == "Tier A (Commercial Vegetable)"
        assert p_sc["revenue"]["revenue_basis"] == "farm_gate_adjusted"
        assert p_sc["farm_gate_ratio"]["farm_share_sample_count"] == 5
        assert p_sc["farm_gate_ratio"]["low_sample_farm_share"] is True

        # Tomato has N=19 rows in joined_cost_price.csv (>= 10)
        res_t = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        t_sc = res_t["ranked_scenarios"][0]
        assert t_sc["farm_gate_ratio"]["farm_share_sample_count"] == 19
        assert t_sc["farm_gate_ratio"]["low_sample_farm_share"] is False

    def test_tier_a_price_source_and_staleness_flags(self):
        """Validates model_forecast vs historical_seasonal_average and stale_price flags."""
        # Forward horizon h=12 (target Nov 17, 2026) -> stale_price is False
        res_h12 = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], horizon_weeks=12)
        s_h12 = res_h12["ranked_scenarios"][0]
        assert s_h12["price"]["price_source_type"] == "model_forecast (h=12)"
        assert s_h12["flags"]["stale_price"] is False

        # Past horizon h=4 (target Sept 22, 2026) -> stale_price is True
        res_h4 = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], horizon_weeks=4)
        s_h4 = res_h4["ranked_scenarios"][0]
        assert s_h4["price"]["price_source_type"] == "model_forecast (h=4)"
        assert s_h4["flags"]["stale_price"] is True

        # Green Chilli with natural January harvest beyond 12 weeks -> historical_seasonal_average
        res_gc = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Green Chilli"])
        s_gc = res_gc["ranked_scenarios"][0]
        assert s_gc["price"]["price_source_type"] == "historical_seasonal_average"
        assert s_gc["flags"]["stale_price"] is False

    def test_tier_b_historical_farm_gate_median(self):
        """Tier B crops use median Price_of_Produce from recent 3 survey years, flagging fewer_than_3_years."""
        # Maize in Anuradhapura has 8 survey years, recent 3 years observed (N=3)
        # Default behavior: PROFIT_DISPLAY_TIER_B=False returns cost_only
        res_m = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"])
        m_sc = res_m["ranked_scenarios"][0]
        assert m_sc["tier"] == "Tier B (Field Crop/Grain/Tuber)"
        assert m_sc["revenue"]["revenue_basis"] == "historical_farm_gate_median"
        assert m_sc["price"]["price_source_type"] == "historical_farm_gate_median"
        assert m_sc["price"]["fewer_than_3_years_data"] is False
        assert m_sc["gross_margin"]["margin_status"] == "cost_only"
        assert m_sc["break_even_price_lkr_kg"] is not None
        assert m_sc["latest_observed_farm_gate_price"] is not None
        assert m_sc["latest_observed_price_year"] is not None

        # When profit_display_tier_b=True is explicitly enabled: computable
        res_m_enabled = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"], profit_display_tier_b=True)
        m_sc_enabled = res_m_enabled["ranked_scenarios"][0]
        assert m_sc_enabled["gross_margin"]["margin_status"] == "computable"
        assert m_sc_enabled["gross_margin"]["p50_margin_lkr"] is not None

        # Cowpea in Monaragala has only 1 survey year (2024) -> fewer_than_3_years_data is True
        res_c = optimize_cropping_plan(district="Monaragala", season="Maha", crops=["Cowpea"])
        c_sc = (res_c["ranked"] or res_c["not_rankable"])[0]
        assert c_sc["price"]["fewer_than_3_years_data"] is True


# =============================================================================
# 5. MONTE CARLO UNCERTAINTY & BENCHMARKING
# =============================================================================

class TestMonteCarloAndBenchmark:
    def test_seeded_run_reproducible(self):
        """Running with fixed seed=42 produces 100% deterministic results."""
        run1 = simulate_margin_uncertainty(
            predicted_cost=300000.0, cost_lower=250000.0, cost_upper=360000.0,
            price_point=200.0, price_lower=160.0, price_upper=250.0,
            yield_point=3500.0, farm_share_point=48.57, seed=42
        )
        run2 = simulate_margin_uncertainty(
            predicted_cost=300000.0, cost_lower=250000.0, cost_upper=360000.0,
            price_point=200.0, price_lower=160.0, price_upper=250.0,
            yield_point=3500.0, farm_share_point=48.57, seed=42
        )
        assert run1 == run2
        assert run1["p10_margin_lkr"] <= run1["p50_margin_lkr"] <= run1["p90_margin_lkr"]
        assert 0.0 <= run1["prob_negative_margin"] <= 1.0

    def test_benchmark_cost_below_inside_above(self):
        """Tests benchmark_cost for below, inside, and above classifications with recalibrated conformal interval."""
        # Lower conformal bound for Tomato in Badulla Maha is ~488,070 LKR, upper bound is ~1,025,606 LKR
        res_below = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=200000.0)
        assert res_below["classification"] == "below"

        res_inside = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=600000.0)
        assert res_inside["classification"] == "inside"

        res_above = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=1200000.0)
        assert res_above["classification"] == "above"

        # Under legacy fixed sigma, 850,000 LKR would be classified as 'above' (upper bound ~612,835 LKR)
        res_fixed_above = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=850000.0, use_conformal=False)
        assert res_fixed_above["classification"] == "above"

    def test_benchmark_cost_unsupported_error(self):
        """Unsupported combination in benchmark_cost returns error."""
        res = benchmark_cost("Tomato", "Ampara", "Maha", reported_cost=300000.0)
        assert res["status"] == "error"
        assert res["error_code"] == "UNSUPPORTED_COMBINATION"


# =============================================================================
# 6. PLANTING TIMING, SEASONALITY & UNSUPPORTED LEVERS
# =============================================================================

class TestPlantingTimingAndUnsupportedLevers:
    def test_planting_timing_green_chilli_linked_others_no_calendar(self):
        """Green Chilli links calendar & variety maturity data; all other crops return NO_CALENDAR."""
        # Green Chilli
        h_win, h_month, h_status, maturity = resolve_harvest_window("Green Chilli", "Anuradhapura", "Maha")
        assert h_win == "December W3 - January W4"
        assert h_month == 1
        assert maturity is not None
        assert len(maturity["varieties"]) == 6
        assert "M.I 2" in [v["name"] for v in maturity["varieties"]]

        # Tomato returns NO_CALENDAR
        t_win, t_month, t_status, t_mat = resolve_harvest_window("Tomato", "Badulla", "Maha")
        assert t_win is None
        assert t_status == "NO_CALENDAR: planting timing not supported"
        assert t_mat is None

    def test_harvest_month_price_seasonality_tier_a(self):
        """get_tier_a_price_seasonality returns 12 months of retail & farm-gate prices labeled historical_seasonality."""
        res = get_tier_a_price_seasonality(crop="Tomato")
        assert res["crop"] == "Tomato"
        assert res["price_source_type"] == "historical_seasonality"
        assert len(res["monthly_seasonality"]) == 12
        m1 = res["monthly_seasonality"][0]
        assert m1["month"] == 1
        assert m1["retail_price_mean_lkr_kg"] > 0
        assert m1["farm_gate_price_lkr_kg"] > 0
        assert m1["price_source_type"] == "historical_seasonality"

    def test_explicit_not_supported_levers_present(self):
        """Optimizer response contains explicit not_supported_levers dictionary."""
        res = optimize_cropping_plan(district="Badulla", season="Maha")
        levers = res["not_supported_levers"]
        assert "fertilizer_reduction" in levers
        assert "district_change_for_price" in levers
        assert "planting_week_effects_on_cost" in levers
        assert "NOT_SUPPORTED" in levers["fertilizer_reduction"]
        assert "NOT_SUPPORTED" in levers["district_change_for_price"]
        assert "NOT_SUPPORTED" in levers["planting_week_effects_on_cost"]


# =============================================================================
# 7. TIER B RECENCY GUARD & JOINT SAMPLING TESTS
# =============================================================================

class TestRecencyGuardAndJointSampling:
    def test_tier_b_stale_year_marked_not_computable(self):
        """Tier B crop surveyed prior to 2023 sets price_year_stale and marks margin not computable."""
        # Red Onion in Trincomalee was surveyed in 2014, 2015, 2016, 2019 (< 2023)
        res = optimize_cropping_plan(district="Trincomalee", season="Maha", crops=["Red Onion"])
        all_sc = res["ranked"] + res["not_rankable"]
        assert len(all_sc) > 0
        sc = all_sc[0]
        assert sc["tier"] == "Tier B (Field Crop/Grain/Tuber)"
        assert sc["flags"]["price_year_stale"] is True
        assert sc["price"]["price_year_stale"] is True
        assert max(sc["price"]["price_years_used"]) < 2023
        assert sc["gross_margin"]["margin_status"] == "not_computable"
        assert "price_year_stale" in sc["gross_margin"]["reason"]

    def test_tier_b_recent_year_computable(self):
        """Tier B crop surveyed in 2023 or later is cost_only by default or computable if profit_display_tier_b=True."""
        # Maize in Anuradhapura was surveyed in recent years including 2023/2024
        # Default behavior: PROFIT_DISPLAY_TIER_B=False returns cost_only
        res = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"])
        sc = res["ranked_scenarios"][0]
        assert sc["flags"]["price_year_stale"] is False
        assert sc["gross_margin"]["margin_status"] == "cost_only"
        assert len(sc["price"]["price_years_used"]) > 0
        assert max(sc["price"]["price_years_used"]) >= 2023

        # Enabled flag gives computable
        res_comp = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"], profit_display_tier_b=True)
        sc_comp = res_comp["ranked_scenarios"][0]
        assert sc_comp["gross_margin"]["margin_status"] == "computable"

    def test_joint_sampling_fallback_flag(self):
        """Groups with N < 5 fall back to crop/district with flag yield_price_fallback_to_crop_district."""
        # Big Onion in Matale Maha has N=1 (< 5), pooling to Matale district yields N=9
        res = optimize_cropping_plan(district="Matale", season="Maha", crops=["Big Onion"])
        sc = (res["ranked"] or res["not_rankable"])[0]
        assert sc["flags"]["yield_price_fallback_to_crop_district"] is True
        assert sc["price"]["yield_price_fallback_to_crop_district"] is True
        assert len(sc["price"]["price_years_used"]) > 1


# =============================================================================
# 8. RECALIBRATION, RANKING VALIDATION & BACKTEST CAVEATS
# =============================================================================

class TestRecalibrationAndRankingValidation:
    def test_ranking_validated_field_is_false_with_reason(self):
        """Optimizer response explicitly sets ranking_validated = False with one-sentence justification."""
        res = optimize_cropping_plan(district="Badulla", season="Maha")
        assert "ranking_validated" in res
        assert res["ranking_validated"] is False
        assert "ranking_validated_reason" in res
        assert "within-district rank correlation was not distinguishable" in res["ranking_validated_reason"].lower()
        assert res["summary"]["ranking_validated"] is False
        assert "within-district rank correlation" in res["summary"]["ranking_validated_reason"].lower()

    def test_tier_a_backtest_caveat_present(self):
        """Tier A crops have backtest_caveat with Part A decomposition statistics; Tier B has None."""
        # Tomato (Tier A) in Badulla
        res_t = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        t_sc = res_t["ranked_scenarios"][0]
        assert t_sc["tier"] == "Tier A (Commercial Vegetable)"
        assert t_sc["backtest_caveat"] is not None
        assert "total_price_ratio" in t_sc["backtest_caveat"]
        assert "retail_level_error" in t_sc["backtest_caveat"]
        assert "farm_share_error" in t_sc["backtest_caveat"]
        assert "caveat" in t_sc["backtest_caveat"]
        assert t_sc["backtest_caveat"]["n_held_out_observations"] == 8

        # Maize (Tier B) in Anuradhapura
        res_m = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"])
        m_sc = res_m["ranked_scenarios"][0]
        assert m_sc["tier"] == "Tier B (Field Crop/Grain/Tuber)"
        assert m_sc["backtest_caveat"] is None

    def test_conformal_cost_interval_and_bias_note(self):
        """Economic cost reports empirical conformal 80% bounds and cost_bias_note."""
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc = res["ranked_scenarios"][0]
        ec = sc["predicted_cost"]["economic_cost"]
        assert ec["interval_type"] == "empirical_conformal"
        assert ec["confidence_level"] == 0.80
        assert ec["interval_multipliers"] == [0.923, 1.799]
        assert ec["cost_bias_note"] == 0.939
        assert ec["lower_bound_lkr"] < ec["total_lkr"] < ec["upper_bound_lkr"]

    def test_precomputed_display_fields(self):
        """Precomputed display fields are available without requiring language model math."""
        # Tomato (Tier A) in Badulla
        res_t = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc_t = res_t["ranked_scenarios"][0]
        assert sc_t["typical_cost_underestimate_pct"] == 11.7
        assert sc_t["typical_cost_underestimate_n"] == 23
        assert sc_t["realized_cost_higher_than_predicted_pct"] == 13.2
        assert sc_t["realized_cost_higher_than_predicted_n"] == 23
        assert sc_t["realized_cost_note"] == "In 2024-2025 surveys, actual costs were typically 13.2% higher than predicted (N=23)."
        assert "wide" in sc_t["interval_coverage_note"]
        assert "coverage varied by year" in sc_t["interval_coverage_note"]
        assert "post-devaluation transitional shock" not in sc_t["interval_coverage_note"]
        assert "partly in-sample" in sc_t["interval_coverage_note"]
        assert sc_t["interval_low"] == sc_t["predicted_cost"]["economic_cost"]["lower_bound_lkr"]
        assert sc_t["interval_high"] == sc_t["predicted_cost"]["economic_cost"]["upper_bound_lkr"]
        assert sc_t["break_even_gap_lkr_kg"] is not None
        assert isinstance(sc_t["break_even_gap_explanation"], str)
        assert len(sc_t["break_even_gap_explanation"]) > 20
        # Check gap computation: break_even_price - latest_observed_price
        expected_gap = round(sc_t["break_even_price_lkr_kg"] - sc_t["latest_observed_farm_gate_price"], 2)
        assert sc_t["break_even_gap_lkr_kg"] == expected_gap
        # Check cost reference fields
        assert sc_t["cost_reference_year"] is not None
        assert sc_t["cost_reference_cost_lkr"] is not None
        assert isinstance(sc_t["cost_ratio_explanation"], str)

        # Maize (Tier B) in Anuradhapura
        res_m = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"])
        sc_m = res_m["ranked_scenarios"][0]
        assert sc_m["typical_cost_underestimate_pct"] == 12.7
        assert sc_m["typical_cost_underestimate_n"] == 94
        assert sc_m["realized_cost_higher_than_predicted_pct"] == 14.5
        assert sc_m["realized_cost_higher_than_predicted_n"] == 94
        assert sc_m["realized_cost_note"] == "In 2024-2025 surveys, actual costs were typically 14.5% higher than predicted (N=94)."
        assert "wide" in sc_m["interval_coverage_note"]
        assert "coverage varied by year" in sc_m["interval_coverage_note"]
        assert "post-devaluation transitional shock" not in sc_m["interval_coverage_note"]
        assert "partly in-sample" in sc_m["interval_coverage_note"]
        assert sc_m["interval_low"] == sc_m["predicted_cost"]["economic_cost"]["lower_bound_lkr"]
        assert sc_m["interval_high"] == sc_m["predicted_cost"]["economic_cost"]["upper_bound_lkr"]
        assert isinstance(sc_m["break_even_gap_explanation"], str)

    def test_stale_price_guard_on_break_even_gap(self):
        """When latest_observed_price_year < 2023, break_even_gap is None and explanation notes stale year."""
        # Bitter Gourd in Hambantota has latest survey price in 2022 (< 2023)
        res = optimize_cropping_plan(district="Hambantota", season="Maha", crops=["Bitter Gourd"])
        sc = (res["ranked"] or res["not_rankable"])[0]
        assert sc["latest_observed_price_year"] < 2023
        assert sc["latest_price_year_stale"] is True
        assert sc["flags"]["latest_price_year_stale"] is True
        assert sc["break_even_gap_lkr_kg"] is None
        assert "too old to compare" in sc["break_even_gap_explanation"]
        assert str(sc["latest_observed_price_year"]) in sc["break_even_gap_explanation"]

        # Tomato in Badulla has recent survey price in 2024 (>= 2023)
        res_t = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc_t = res_t["ranked_scenarios"][0]
        assert sc_t["latest_observed_price_year"] >= 2023
        assert sc_t["latest_price_year_stale"] is False
        assert sc_t["flags"]["latest_price_year_stale"] is False
        assert sc_t["break_even_gap_lkr_kg"] is not None
        assert "too old to compare" not in sc_t["break_even_gap_explanation"]

    def test_stale_cost_reference_year_guard(self):
        """When cost_reference_year < 2022, cost_ratio_to_reference is None and explanation notes stale year."""
        # Badulla Capsicum Maha Rainfed has latest survey cost in 2018 (< 2022)
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Capsicum"], irrigation_type="Rainfed")
        sc = (res["ranked"] or res["not_rankable"])[0]
        assert sc["cost_reference_year"] == 2018
        assert sc["cost_reference_year_stale"] is True
        assert sc["flags"]["cost_reference_year_stale"] is True
        assert sc["cost_ratio_to_reference"] is None
        assert "too old to compare" in sc["cost_ratio_explanation"]
        assert "2018" in sc["cost_ratio_explanation"]

        # Badulla Tomato Maha Irrigated has latest survey cost in 2024 (>= 2022)
        res_t = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], irrigation_type="Irrigated")
        sc_t = res_t["ranked_scenarios"][0]
        assert sc_t["cost_reference_year"] == 2024
        assert sc_t["cost_reference_year_stale"] is False
        assert sc_t["flags"]["cost_reference_year_stale"] is False
        assert sc_t["cost_ratio_to_reference"] is not None
        assert isinstance(sc_t["cost_ratio_to_reference"], float)
        assert "Predicted 2026 economic cost" in sc_t["cost_ratio_explanation"]

    def test_tier_a_farm_share_stress_test(self):
        """Tier A outputs include farm_share_recent_median, farm_share_recent_n; stress_margin_p50 is None in reference_only mode and simulated in scenario mode."""
        # Tomato has 5 recent survey rows (>= 2024) in joined_cost_price.csv
        # In default reference_only mode, simulated margins are suppressed
        res = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc = res["ranked_scenarios"][0]
        assert sc["farm_share_recent_median"] == 54.25
        assert sc["farm_share_recent_n"] == 5
        assert sc["stress_margin_p50"] is None
        assert sc["low_evidence"] is False
        assert sc["farm_gate_ratio"]["farm_share_recent_median"] == 54.25
        assert sc["farm_gate_ratio"]["stress_margin_p50"] is None

        # In scenario mode, simulation runs and stress_margin_p50 is populated
        res_scen = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], profit_display_tier_a="scenario")
        sc_scen = res_scen["ranked_scenarios"][0]
        assert sc_scen["stress_margin_p50"] is not None
        assert sc_scen["farm_gate_ratio"]["stress_margin_p50"] is not None

        # Maize (Tier B) has None for recent farm share stress fields
        res_m = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Maize"])
        sc_m = res_m["ranked_scenarios"][0]
        assert sc_m["farm_share_recent_median"] is None
        assert sc_m["stress_margin_p50"] is None

    def test_low_evidence_flag_and_caveat(self):
        """Crops with fewer than 3 held-out rows set low_evidence=True and carry it into caveat."""
        # Capsicum has N=2 held-out rows in 2023-2025 backtest
        res_cap = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Capsicum"])
        sc_cap = [s for s in res_cap["ranked_scenarios"] if s["crop"] == "Capsicum"][0]
        assert sc_cap["low_evidence"] is True
        assert sc_cap["backtest_caveat"]["low_evidence"] is True
        assert "LOW EVIDENCE" in sc_cap["backtest_caveat"]["caveat"]

        # Tomato has N=8 held-out rows
        res_tom = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc_tom = res_tom["ranked_scenarios"][0]
        assert sc_tom["low_evidence"] is False
        assert sc_tom["backtest_caveat"]["low_evidence"] is False
        assert "LOW EVIDENCE" not in sc_tom["backtest_caveat"]["caveat"]

    def test_calibration_window_and_bias_correction_options(self):
        """Test recent-window calibration and bias correction config switches."""
        # Default: expanding window, no bias correction
        res_def = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"])
        sc_def = res_def["ranked_scenarios"][0]
        ec_def = sc_def["predicted_cost"]["economic_cost"]
        assert ec_def["calibration_window"] == "expanding"
        assert ec_def["bias_corrected"] is False
        assert ec_def["interval_multipliers"] == [0.923, 1.799]

        # Recent 3-year window enabled
        res_rec = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], use_recent_window=True)
        sc_rec = res_rec["ranked_scenarios"][0]
        ec_rec = sc_rec["predicted_cost"]["economic_cost"]
        assert ec_rec["calibration_window"] == "rolling_3yr"
        assert ec_rec["interval_multipliers"] == [0.870, 1.686]
        # Width is narrower: 1.686 - 0.870 = 0.816x vs 1.799 - 0.923 = 0.876x
        assert (ec_rec["interval_multipliers"][1] - ec_rec["interval_multipliers"][0]) < (ec_def["interval_multipliers"][1] - ec_def["interval_multipliers"][0])

        # Bias correction enabled
        res_bias = optimize_cropping_plan(district="Badulla", season="Maha", crops=["Tomato"], apply_bias_correction=True)
        sc_bias = res_bias["ranked_scenarios"][0]
        ec_bias = sc_bias["predicted_cost"]["economic_cost"]
        assert ec_bias["bias_corrected"] is True
        # Cost is scaled up: total_lkr / 0.939
        assert ec_bias["total_lkr"] > ec_def["total_lkr"]
        assert round(ec_def["total_lkr"] / 0.939, 2) == pytest.approx(ec_bias["total_lkr"], rel=1e-3)

    def test_benchmark_cost_precomputed_display_fields(self):
        """benchmark_cost returns interval_low, interval_high, typical_cost_underestimate_pct, and options."""
        bm = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=600000.0)
        assert "interval_low" in bm
        assert "interval_high" in bm
        assert bm["interval_low"] == bm["lower_bound_lkr"]
        assert bm["interval_high"] == bm["upper_bound_lkr"]
        assert bm["typical_cost_underestimate_pct"] == 11.7
        assert bm["typical_cost_underestimate_n"] == 23
        assert bm["realized_cost_higher_than_predicted_pct"] == 13.2
        assert bm["realized_cost_higher_than_predicted_n"] == 23
        assert bm["realized_cost_note"] == "In 2024-2025 surveys, actual costs were typically 13.2% higher than predicted (N=23)."
        assert "wide" in bm["interval_coverage_note"]
        assert "coverage varied by year" in bm["interval_coverage_note"]
        assert "post-devaluation transitional shock" not in bm["interval_coverage_note"]
        assert "partly in-sample" in bm["interval_coverage_note"]
        assert bm["calibration_window"] == "expanding"
        assert bm["bias_corrected"] is False

        # With recent window
        bm_rec = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=600000.0, use_recent_window=True)
        assert bm_rec["calibration_window"] == "rolling_3yr"
        assert bm_rec["upper_bound_lkr"] < bm["upper_bound_lkr"]

    def test_quarantine_defective_residuals_file(self):
        """scratch/rolling_cost_residuals_2019_2025.csv is quarantined/deleted; reading it fails."""
        workspace = Path(__file__).resolve().parent.parent.parent
        defective_name = "rolling_cost_" + "residuals_2019_2025.csv"
        defective_path = workspace / "scratch" / defective_name
        # Assert defective file does not exist (quarantined/deleted)
        assert not defective_path.exists(), f"Defective residual file {defective_name} must be quarantined or deleted!"

        # Assert attempting to read the defective file directly raises FileNotFoundError
        with pytest.raises(FileNotFoundError):
            pd.read_csv(defective_path)

        # Assert clean live-aligned residuals file exists and has 320 rows
        clean_path = workspace / "scratch" / "rolling_origin_residuals_live_aligned_2019_2025.csv"
        assert clean_path.exists(), f"Clean live-aligned residuals file {clean_path} must exist!"
        df_clean = pd.read_csv(clean_path)
        assert len(df_clean) == 320
        assert set(["year", "crop", "district", "season", "irrigation", "is_tier_a", "actual_cost", "pred_cost", "log_residual"]).issubset(df_clean.columns)

        # Assert no active production module in agent/optimizer/ references the defective file
        agent_opt_dir = workspace / "agent" / "optimizer"
        for py_file in agent_opt_dir.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            assert defective_name not in content, f"Active code in {py_file} references defective residuals file!"

    def test_typical_cost_estimate_and_cost_reading_note(self):
        """Tests typical_cost_estimate_lkr and cost_reading_note in optimizer and benchmark."""
        plan = optimize_cropping_plan(district="Badulla", crops=["Tomato"], season="Maha", irrigation_type="Irrigated")
        assert len(plan["ranked_scenarios"]) > 0
        sc = plan["ranked_scenarios"][0]

        pred_cost = sc["predicted_cost"]["economic_cost"]["total_lkr"]
        expected_typical = round(pred_cost * 1.1321, 2)
        assert sc["typical_cost_estimate_lkr"] == expected_typical
        assert "13.2% higher" in sc["cost_reading_note"]
        assert "N=23" in sc["cost_reading_note"]
        assert sc["predicted_cost"]["typical_cost_estimate_lkr"] == expected_typical

        # Benchmark
        bm = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=500000.0)
        assert bm["typical_cost_estimate_lkr"] == round(bm["predicted_cost_per_acre_lkr"] * 1.1321, 2)
        assert "13.2% higher" in bm["cost_reading_note"]

    def test_adjusted_break_even_and_stale_price_guard(self):
        """Tests break_even_price_adjusted_lkr_kg and stale price guard on adjusted gap."""
        # Tier A active price
        plan = optimize_cropping_plan(district="Badulla", crops=["Tomato"], season="Maha", irrigation_type="Irrigated")
        sc = plan["ranked_scenarios"][0]
        yield_kg = sc["yield"]["yield_kg_ac"]
        expected_be_adj = round(sc["typical_cost_estimate_lkr"] / yield_kg, 2)
        assert sc["break_even_price_adjusted_lkr_kg"] == expected_be_adj
        assert sc["break_even_gap_adjusted_lkr_kg"] == round(expected_be_adj - sc["latest_observed_farm_gate_price"], 2)
        assert "Adjusted break-even price" in sc["break_even_gap_adjusted_explanation"] or "covers" in sc["break_even_gap_adjusted_explanation"]

        # Tier B with stale price (< 2023)
        plan_stale = optimize_cropping_plan(district="Anuradhapura", crops=["Gingelly"], season="Maha", irrigation_type="Unspecified", profit_display_tier_b=True)
        assert len(plan_stale["not_rankable"]) > 0
        sc_stale = plan_stale["not_rankable"][0]
        assert sc_stale["latest_price_year_stale"] is True
        assert sc_stale["break_even_gap_adjusted_lkr_kg"] is None
        assert "too old to compare" in sc_stale["break_even_gap_adjusted_explanation"]

    def test_cost_draw_method_toggle_and_reproducibility(self):
        """Tests that COST_DRAW_METHOD empirical_residual vs lognormal produces reproducible, distinct draws."""
        # Fixed seed reproducibility for empirical_residual
        run_emp_1 = simulate_margin_uncertainty(
            predicted_cost=300000.0, cost_lower=250000.0, cost_upper=360000.0,
            price_point=200.0, price_lower=160.0, price_upper=250.0,
            yield_point=3500.0, farm_share_point=48.57, seed=42,
            cost_draw_method="empirical_residual"
        )
        run_emp_2 = simulate_margin_uncertainty(
            predicted_cost=300000.0, cost_lower=250000.0, cost_upper=360000.0,
            price_point=200.0, price_lower=160.0, price_upper=250.0,
            yield_point=3500.0, farm_share_point=48.57, seed=42,
            cost_draw_method="empirical_residual"
        )
        assert run_emp_1 == run_emp_2
        assert run_emp_1["cost_draw_method"] == "empirical_residual"

        # Fixed seed reproducibility for lognormal
        run_log = simulate_margin_uncertainty(
            predicted_cost=300000.0, cost_lower=250000.0, cost_upper=360000.0,
            price_point=200.0, price_lower=160.0, price_upper=250.0,
            yield_point=3500.0, farm_share_point=48.57, seed=42,
            cost_draw_method="lognormal"
        )
        assert run_log["cost_draw_method"] == "lognormal"

        # Because empirical residuals are right-skewed and positively centered, emp P50 margin is lower
        assert run_emp_1["p50_margin_lkr"] < run_log["p50_margin_lkr"]
        assert run_emp_1["prob_negative_margin"] > run_log["prob_negative_margin"]

    def test_neutral_benchmark_advice_below(self):
        """Tests that benchmark advice for 'below' class contains no unverified efficiency claims."""
        bm = benchmark_cost("Tomato", "Badulla", "Maha", reported_cost=200000.0)
        assert bm["classification"] == "below"
        assert "efficient" not in bm["advice"].lower()
        assert "under-applied" not in bm["advice"].lower()
        assert "below the lower 80% prediction bound" in bm["advice"]

    def test_cost_draw_centre_note_tier_a(self):
        """Tier A outputs must report cost_draw_centre_note documenting the +8.3% centre (N=57)."""
        res_a = optimize_cropping_plan("Badulla", "Maha", crops=["Tomato"])
        sc_a = res_a["ranked_scenarios"][0]
        assert sc_a["cost_draw_centre_note"] is not None
        assert "+8.3%" in sc_a["cost_draw_centre_note"]
        assert "N=57" in sc_a["cost_draw_centre_note"]
        assert "centred below" in sc_a["cost_draw_centre_note"]
        assert "+13.2%" in sc_a["cost_draw_centre_note"]
        assert "N=23" in sc_a["cost_draw_centre_note"]
        assert sc_a["predicted_cost"]["economic_cost"]["cost_draw_centre_note"] == sc_a["cost_draw_centre_note"]

        # Tier B scenarios must have cost_draw_centre_note as None
        res_b = optimize_cropping_plan("Anuradhapura", "Maha", crops=["Paddy"])
        sc_b = res_b["ranked_scenarios"][0]
        assert sc_b["cost_draw_centre_note"] is None

    def test_tier_a_reference_only_display_mode(self):
        """In reference_only mode (default), simulated margin percentiles are withheld; reference margins are provided."""
        assert PROFIT_DISPLAY_TIER_A == "reference_only"
        res = optimize_cropping_plan("Badulla", "Maha", crops=["Tomato"])
        sc = res["ranked_scenarios"][0]

        # Simulation percentiles withheld
        assert sc["gross_margin"]["margin_status"] == "reference_only"
        assert sc["gross_margin"]["p10_margin_lkr"] is None
        assert sc["gross_margin"]["p50_margin_lkr"] is None
        assert sc["gross_margin"]["p90_margin_lkr"] is None
        assert sc["gross_margin"]["prob_negative_margin"] is None
        assert sc["stress_margin_p50"] is None
        assert sc["validation_note"] is None
        assert sc["gross_margin"]["validation_note"] is None

        # Reference margin and cost range returned
        assert sc["reference_margin_latest_lkr"] is not None
        assert sc["reference_margin_year"] >= 2023
        assert sc["reference_margin_n"] > 0
        assert sc["reference_margin_stale"] is False
        assert "after counting family labour and own land at estimated value (economic cost)" in sc["reference_margin_note"]
        assert "This is what happened, not a forecast." in sc["reference_margin_note"]
        assert sc["ranking_basis"] == "latest_survey_margin_comparable_farms"

        # Cost range and typical cost returned
        assert sc["interval_low"] is not None
        assert sc["interval_high"] is not None
        assert sc["typical_cost_estimate_lkr"] is not None
        assert sc["break_even_price_adjusted_lkr_kg"] is not None
        assert sc["latest_observed_farm_gate_price"] is not None
        assert sc["latest_observed_price_year"] is not None

    def test_tier_a_scenario_display_mode(self):
        """In scenario mode, full simulation output is returned alongside the mandatory validation note."""
        res = optimize_cropping_plan("Badulla", "Maha", crops=["Tomato"], profit_display_tier_a="scenario")
        sc = res["ranked_scenarios"][0]

        # Simulation percentiles populated
        assert sc["gross_margin"]["margin_status"] == "computable"
        assert sc["gross_margin"]["p10_margin_lkr"] is not None
        assert sc["gross_margin"]["p50_margin_lkr"] is not None
        assert sc["gross_margin"]["p90_margin_lkr"] is not None
        assert sc["gross_margin"]["prob_negative_margin"] is not None
        assert sc["stress_margin_p50"] is not None

        # Mandatory validation note attached
        assert sc["validation_note"] == TIER_A_SCENARIO_VALIDATION_NOTE
        assert sc["gross_margin"]["validation_note"] == TIER_A_SCENARIO_VALIDATION_NOTE
        assert "predicted loss probability 47.7% vs realized 5.1%" in sc["validation_note"]
        assert "use for illustration only." in sc["validation_note"]

        # Reference margin and ranking basis remain consistent
        assert sc["reference_margin_latest_lkr"] is not None
        assert sc["ranking_basis"] == "latest_survey_margin_comparable_farms"

    def test_reference_margin_stale_rule(self):
        """When latest survey year is before 2023, reference_margin_latest_lkr is null with explanation."""
        # Badulla Capsicum Maha Rainfed has latest survey data from 2018 (< 2023)
        res = optimize_cropping_plan("Badulla", "Maha", crops=["Capsicum"], irrigation_type="Rainfed")
        assert len(res["not_rankable"]) > 0
        assert len(res["ranked"]) == 0
        sc = res["not_rankable"][0]

        assert sc["not_rankable_reason"] == "no reference margin"
        assert sc["ranking_basis"] == "not_ranked"
        assert sc["reference_margin_latest_lkr"] is None
        assert sc["reference_margin_stale"] is True
        assert sc["reference_margin_year"] is not None
        assert sc["reference_margin_year"] < 2023
        assert "too old" in sc["reference_margin_note"]
        assert "too old" in sc["reference_margin_explanation"]

    def test_ranking_by_reference_margin_latest_lkr(self):
        """Scenarios are ranked by reference_margin_latest_lkr descending with unrankables separated."""
        res = optimize_cropping_plan("Badulla", "Maha", crops=["Tomato", "Capsicum"])
        ranked = res["ranked"]
        not_rankable = res["not_rankable"]
        assert len(ranked) >= 2
        assert len(not_rankable) >= 1

        # Check ranking_validated is False
        assert res["ranking_validated"] is False
        assert "reference_years_used" in res
        assert len(res["reference_years_used"]) > 0

        # Check ordering: scenarios with reference_margin_latest_lkr are strictly in descending order
        margins = [s["reference_margin_latest_lkr"] for s in ranked]
        assert all(m is not None for m in margins)
        for i in range(len(margins) - 1):
            assert margins[i] >= margins[i + 1]

        # Check ranking_basis on scenarios in ranked
        for s in ranked:
            assert s["ranking_basis"] == "latest_survey_margin_comparable_farms"
            assert s["rank"] is not None
            assert s["not_rankable_reason"] is None

        # Check not_rankable items
        for s in not_rankable:
            assert s["ranking_basis"] == "not_ranked"
            assert s["rank"] is None
            assert s["not_rankable_reason"] is not None

    def test_reference_year_comparability_window(self):
        """When ranking, only group scenarios whose reference_margin_year values differ by at most 1."""
        # In Hambantota across Brinjal, Paddy, and Green Gram:
        # Brinjal Yala (2025), Paddy Yala (2025), Paddy Maha (2024) fall in window [2024, 2025].
        # Green Gram Maha Rainfed (2023) has |2025 - 2023| = 2 > 1, so it is outside the window.
        res = optimize_cropping_plan(district="Hambantota", crops=["Brinjal", "Paddy", "Green Gram"])
        ranked = res["ranked"]
        not_rankable = res["not_rankable"]

        # Window used must be [2024, 2025]
        assert res["reference_years_used"] == [2024, 2025]
        assert res["summary"]["reference_years_used"] == [2024, 2025]

        # All ranked scenarios must have reference_margin_year in [2024, 2025]
        for s in ranked:
            assert s["reference_margin_year"] in [2024, 2025]
            assert s["ranking_basis"] == "latest_survey_margin_comparable_farms"

        # Green Gram Maha Rainfed (2023) must be in not_rankable with reason "reference years differ"
        gg_outside = [s for s in not_rankable if s["crop"] == "Green Gram" and s["season"] == "Maha" and s["irrigation_type"] == "Rainfed"]
        assert len(gg_outside) == 1
        assert gg_outside[0]["not_rankable_reason"] == "reference years differ"
        assert gg_outside[0]["reference_margin_year"] == 2023
        assert gg_outside[0]["reference_margin_latest_lkr"] is not None

    def test_reference_margin_low_sample_flag_and_exclusion(self):
        """Scenarios with reference_margin_n < 3 have reference_margin_low_sample = True and go into not_rankable."""
        # Anuradhapura Maha with Paddy and Pumpkin
        res = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Paddy", "Pumpkin"])
        ranked = res["ranked"]
        not_rankable = res["not_rankable"]

        # Paddy Irrigated has N=6 >= 3 -> in ranked
        paddy_ranked = [s for s in ranked if s["crop"] == "Paddy" and s["irrigation_type"] == "Irrigated"]
        assert len(paddy_ranked) == 1
        assert paddy_ranked[0]["reference_margin_low_sample"] is False
        assert paddy_ranked[0]["reference_margin_n"] >= 3

        # Pumpkin Irrigated has year 2023 (not stale), but N=1 < 3 -> low sample
        pumpkin_low = [s for s in not_rankable if s["crop"] == "Pumpkin" and s["irrigation_type"] == "Irrigated"]
        assert len(pumpkin_low) == 1
        assert pumpkin_low[0]["reference_margin_low_sample"] is True
        assert pumpkin_low[0]["not_rankable_reason"] == "low reference sample"
        # Reference margin fields still returned
        assert pumpkin_low[0]["reference_margin_latest_lkr"] is not None
        assert pumpkin_low[0]["reference_margin_year"] == 2023
        assert pumpkin_low[0]["reference_margin_n"] == 1
        assert pumpkin_low[0]["reference_margin_stale"] is False

    def test_separate_lists_and_break_even_fallback_removed(self):
        """Scenarios with no reference margin appear only in not_rankable; break-even fallback removed."""
        # Anuradhapura Maha Gingelly has stale reference margin (< 2023)
        res = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Gingelly"])
        assert len(res["ranked"]) == 0
        assert len(res["not_rankable"]) > 0

        sc = res["not_rankable"][0]
        assert sc["not_rankable_reason"] == "no reference margin"
        assert sc["rank"] is None
        assert sc["ranking_basis"] == "not_ranked"

        # Predicted cost and break-even fields are preserved
        assert sc["predicted_cost"] is not None
        assert sc["break_even_price_lkr_kg"] is not None
        assert sc["break_even_price_adjusted_lkr_kg"] is not None

    def test_extended_reference_margin_note_wording(self):
        """reference_margin_note includes economic cost explanation and non-forecast disclaimer."""
        res = optimize_cropping_plan(district="Anuradhapura", season="Maha", crops=["Paddy"])
        sc = res["ranked"][0]
        expected_phrase = "after counting family labour and own land at estimated value (economic cost)"
        expected_disclaimer = "This is what happened, not a forecast."
        assert expected_phrase in sc["reference_margin_note"]
        assert expected_disclaimer in sc["reference_margin_note"]




