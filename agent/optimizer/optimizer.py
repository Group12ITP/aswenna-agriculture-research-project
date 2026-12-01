"""
Aswenna Deterministic Agricultural Cropping Optimizer (agent/optimizer/optimizer.py)
==================================================================================
Algorithmic smallholder cropping plan optimizer built strictly on empirical tool results,
Department of Agriculture (DOA) survey data, and Central Bank weekly price records.

Core Principles:
----------------
1. Scenarios: Enumerates ONLY combinations observed in coc_model_ready.csv. Treats
   'Unspecified' irrigation as its own category (never as a lever). Compares Irrigated vs
   Rainfed only where both were observed for the same crop/district/season.
2. Candidate Set: Default candidate set is the crops observed in that district. Returns
   an explicit disclaimer that 'not observed' does not mean 'unsuitable'.
3. Cost: Calls predict_cost with Year_Start = current year (2026), flagging extrapolated_year
   (training ended in 2025). Reports configured USD/LKR rate. States both economic cost
   (including imputed) and cash cost using the crop's empirical cash-to-economic ratio.
4. Yield: Samples from empirical Average_Yield_kg_ac for the crop/district/season group.
   Flags low_sample if N < 8. If group has no yield rows, marks profit 'not computable'.
5. Revenue:
   - Tier A (9 commercial vegetables): Retail price x farm_share_of_retail (sampling per-row
     ratios from joined_cost_price.csv, reporting N and flagging N < 10). Forecast price if inside
     valid target, else 4-year seasonal average for harvest month. Flags stale_price=true for past
     horizons (h=1,4,8). Revenue basis = 'farm_gate_adjusted'.
   - Tier B (all other crops): Median Price_of_Produce from most recent 3 survey years for that
     crop/district. Flags low_sample and fewer_than_3_years. Revenue basis = 'historical_farm_gate_median'.
6. Uncertainty: Monte Carlo (N=5000, fixed seed) sampling cost in log-space, price from conformal
   (Tier A) or empirical distribution (Tier B), farm share, and yield under conditional independence.
7. Outputs & Levers: Reports ranked list, planting windows (Green Chilli with variety maturity;
   others return 'NO_CALENDAR: planting timing not supported'), and explicit 'not_supported' list
   for fertilizer reduction, district change for price, and planting-week effects on cost.
8. Zero LLM Calls: Purely deterministic algorithmic execution.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List, Union
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
WIDE_PRICES_PATH = WORKSPACE_ROOT / "Price folder" / "veg_price_forecasting" / "data" / "raw" / "vegetables_wide.csv"
CONFIG_PATH = WORKSPACE_ROOT / "Price folder" / "veg_price_forecasting" / "config.yaml"

from agent.tools.cost_tool import predict_cost
from agent.tools.price_tool import forecast_price
from agent.tools.normalizer import (
    normalize_crop,
    normalize_district,
    normalize_season,
    to_cost_crop,
    to_price_vegetable,
)
from agent.optimizer.scenarios import (
    enumerate_scenarios,
    Scenario,
    SkippedScenario,
    TIER_A_CROPS,
    TIER_A_SAMPLE_COUNTS,
    _REPO,
)
from agent.optimizer.monte_carlo import simulate_margin_uncertainty, Z_80
from agent.optimizer.seasonality import get_tier_a_price_seasonality
from agent.optimizer.config import (
    DEFAULT_USD_LKR_RATE,
    TIER_B_MIN_RECENCY_YEAR,
    TIER_B_MIN_RECENT_COUNT,
    PROFIT_DISPLAY_TIER_A,
    PROFIT_DISPLAY_TIER_B,
    TIER_A_SCENARIO_VALIDATION_NOTE,
    SEASONAL_BASELINE_YEARS,
    CURRENT_YEAR,
    MODEL_TRAINING_END_YEAR,
    DEFAULT_N_SIMULATIONS,
    DEFAULT_SEED,
    USE_CONFORMAL_COST_INTERVALS,
    COST_CONFORMAL_INTERVAL_TIER_A,
    COST_CONFORMAL_INTERVAL_TIER_B,
    COST_CONFORMAL_INTERVAL_TIER_A_RECENT_3YR,
    COST_CONFORMAL_INTERVAL_TIER_B_RECENT_3YR,
    USE_RECENT_WINDOW_CALIBRATION,
    APPLY_COST_BIAS_CORRECTION,
    COST_BIAS_NOTE_TIER_A,
    COST_BIAS_NOTE_TIER_B,
    COST_BIAS_NOTE_POOLED,
    TYPICAL_COST_UNDERESTIMATE_PCT_TIER_A,
    TYPICAL_COST_UNDERESTIMATE_PCT_TIER_B,
    TYPICAL_COST_UNDERESTIMATE_PCT_POOLED,
    TYPICAL_COST_UNDERESTIMATE_N_TIER_A,
    TYPICAL_COST_UNDERESTIMATE_N_TIER_B,
    TYPICAL_COST_UNDERESTIMATE_N_POOLED,
    REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_A,
    REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_B,
    REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_POOLED,
    REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_A,
    REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_B,
    REALIZED_COST_HIGHER_THAN_PREDICTED_N_POOLED,
    REALIZED_COST_NOTE_TIER_A,
    REALIZED_COST_NOTE_TIER_B,
    REALIZED_COST_NOTE_POOLED,
    TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_A,
    TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_B,
    TYPICAL_COST_ESTIMATE_MULTIPLIER_POOLED,
    COST_READING_NOTE_TIER_A,
    COST_READING_NOTE_TIER_B,
    COST_READING_NOTE_POOLED,
    COST_DRAW_CENTRE_NOTE_TIER_A,
    COST_DRAW_CENTRE_NOTE_TIER_B,
    COST_DRAW_METHOD,
    INTERVAL_COVERAGE_NOTE_TIER_A,
    INTERVAL_COVERAGE_NOTE_TIER_B,
    INTERVAL_COVERAGE_NOTE_POOLED,
    LATEST_PRICE_STALE_THRESHOLD_YEAR,
    COST_REFERENCE_STALE_THRESHOLD_YEAR,
    RANKING_VALIDATED,
    RANKING_VALIDATED_REASON,
    TIER_A_BACKTEST_CAVEATS,
    TIER_A_FARM_SHARE_RECENT,
)
from agent.optimizer.residuals import (
    CALIBRATION_LOG_RESIDUALS_TIER_A,
    CALIBRATION_LOG_RESIDUALS_TIER_B,
)

# Crops with low overall sample count (N <= 10) in coc_model_ready.csv
LOW_SAMPLE_CROPS = {
    "Big Onion", "Bitter Gourd", "Capsicum", "Green Gram",
    "Groundnut", "Kurakkan", "Pumpkin", "Soybean", "Sweet Potato"
}

# Spelling fixes from veg_price_forecasting config.yaml
SPELLING_FIXES = {
    "Bitter Guard": "Bitter Gourd",
    "Cabbagge Seed": "Cabbage Seed",
    "Tomatoe No1.": "Tomato No1."
}

# Explicitly unsupported management levers
NOT_SUPPORTED_LEVERS = {
    "fertilizer_reduction": (
        "NOT_SUPPORTED: The Department of Agriculture Cost of Cultivation regression model uses macroeconomic "
        "drivers (USD/LKR, diesel index, wage rates) and does not have parameters for physical fertilizer application "
        "rates (kg/ac of Urea, TSP, MOP). Simulating yield penalties or cost savings from fertilizer reduction is unsupported."
    ),
    "district_change_for_price": (
        "NOT_SUPPORTED: Central Bank vegetable price forecasts are national terminal retail benchmarks derived from "
        "wholesale economic centers and do not vary by production district. Arbitrage across production districts is not modeled."
    ),
    "planting_week_effects_on_cost": (
        "NOT_SUPPORTED: The Cost of Cultivation model is trained on seasonal aggregates (Maha vs. Yala) and does not "
        "model week-level planting shifts. Week-level planting effects on cultivation expenditure are unsupported."
    )
}


# =============================================================================
# HISTORICAL PRICE REPOSITORY
# =============================================================================

class HistoricalPriceRepository:
    """Computes historical seasonal and monthly price averages from vegetables_wide.csv strictly using 4-year seasonal baseline."""

    def __init__(self):
        self._df: Optional[pd.DataFrame] = None
        self._load()

    def _load(self):
        if not WIDE_PRICES_PATH.exists():
            return
        df = pd.read_csv(WIDE_PRICES_PATH)
        df = df.rename(columns=SPELLING_FIXES)
        self._df = df

    def get_historical_price(
        self,
        commodity_name: str,
        month: Optional[int] = None,
        season: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        if self._df is None:
            self._load()
        if self._df is None or commodity_name not in self._df.columns:
            return None

        # Filter strictly to the 4-year seasonal baseline (seasonal_mean_4yr: 2022-2025)
        df_baseline = self._df[self._df["year"].isin(SEASONAL_BASELINE_YEARS)]
        if len(df_baseline) == 0:
            df_baseline = self._df

        # Filter by month or season
        series = None
        if month is not None and 1 <= month <= 12:
            subset = df_baseline[df_baseline["month"] == month][commodity_name].dropna()
            if len(subset) > 0:
                series = subset
                desc = f"historical_monthly_average (Month {month}, seasonal_mean_4yr: {min(SEASONAL_BASELINE_YEARS)}-{max(SEASONAL_BASELINE_YEARS)})"
        elif season is not None:
            norm_s = normalize_season(season)
            months = [10, 11, 12, 1, 2, 3] if norm_s == "Maha" else [4, 5, 6, 7, 8, 9]
            subset = df_baseline[df_baseline["month"].isin(months)][commodity_name].dropna()
            if len(subset) > 0:
                series = subset
                desc = f"historical_seasonal_average ({norm_s}, seasonal_mean_4yr: {min(SEASONAL_BASELINE_YEARS)}-{max(SEASONAL_BASELINE_YEARS)})"

        if series is None or len(series) == 0:
            series = df_baseline[commodity_name].dropna()
            desc = f"historical_overall_average (seasonal_mean_4yr: {min(SEASONAL_BASELINE_YEARS)}-{max(SEASONAL_BASELINE_YEARS)})"

        mean_val = float(series.mean())
        std_val = float(series.std()) if len(series) > 1 else (mean_val * 0.15)
        lo_val = max(0.0, mean_val - (Z_80 * std_val))
        hi_val = mean_val + (Z_80 * std_val)

        return {
            "commodity_name": commodity_name,
            "point_estimate_lkr": round(mean_val, 2),
            "lower_range_lkr": round(lo_val, 2),
            "upper_range_lkr": round(hi_val, 2),
            "std_lkr": round(std_val, 2),
            "sample_count": len(series),
            "price_source_type": "historical_seasonal_average",
            "price_years_used": sorted(list(set(int(y) for y in df_baseline["year"].unique()))),
            "description": desc,
            "source": f"Central Bank of Sri Lanka Weekly Price Bulletins (4-Year Seasonal Mean {min(SEASONAL_BASELINE_YEARS)}-{max(SEASONAL_BASELINE_YEARS)})"
        }


_HIST_PRICES = HistoricalPriceRepository()


# =============================================================================
# OPTIMIZER FUNCTION
# =============================================================================

def optimize_cropping_plan(
    district: Optional[str] = None,
    season: Optional[str] = None,
    crops: Optional[List[str]] = None,
    irrigation_type: Optional[str] = None,
    area_acres: float = 1.0,
    horizon_weeks: Optional[int] = 12,
    seed: int = DEFAULT_SEED,
    n_simulations: int = DEFAULT_N_SIMULATIONS,
    reference_year: int = CURRENT_YEAR,
    usd_lkr_rate: float = DEFAULT_USD_LKR_RATE,
    profit_display_tier_a: Optional[str] = None,
    profit_display_tier_b: Optional[bool] = None,
    use_recent_window: Optional[bool] = None,
    apply_bias_correction: Optional[bool] = None,
    cost_draw_method: Optional[str] = None
) -> Dict[str, Any]:
    """
    Evaluates and ranks agricultural cultivation scenarios for a target district or season.

    Parameters:
    - district: Target agrarian district or None for islandwide
    - season: 'Maha' or 'Yala' (or None for both)
    - crops: Optional list of target crops
    - irrigation_type: 'Irrigated', 'Rainfed', 'Unspecified', or None
    - area_acres: Cultivated land size in acres (default 1.0)
    - horizon_weeks: Price forecasting horizon (1, 4, 8, 12) or None
    - seed: Monte Carlo random seed (default 42)
    - n_simulations: Monte Carlo iterations (default 5000)
    - reference_year: Cost baseline year (defaults to current year 2026, flagged as extrapolated)
    - usd_lkr_rate: Configured exchange rate anchor (default 300.73, CBSL middle rate anchor)
    - profit_display_tier_b: Whether to display profit margins for Tier B crops (default None uses PROFIT_DISPLAY_TIER_B config)
    - use_recent_window: Whether to use rolling 3-year window for conformal cost intervals (default None uses USE_RECENT_WINDOW_CALIBRATION)
    - apply_bias_correction: Whether to apply multiplicative cost bias correction (default None uses APPLY_COST_BIAS_CORRECTION)
    - cost_draw_method: 'empirical_residual' (default) or 'lognormal' (legacy)

    Returns:
    - Structured dictionary with ranked scenarios, skipped scenarios, and audit provenance.
    """
    active_profit_display_tier_a = (profit_display_tier_a or PROFIT_DISPLAY_TIER_A).lower()
    active_profit_display_tier_b = PROFIT_DISPLAY_TIER_B if profit_display_tier_b is None else bool(profit_display_tier_b)
    active_use_recent_window = USE_RECENT_WINDOW_CALIBRATION if use_recent_window is None else bool(use_recent_window)
    active_bias_correction = APPLY_COST_BIAS_CORRECTION if apply_bias_correction is None else bool(apply_bias_correction)
    active_cost_draw_method = cost_draw_method or COST_DRAW_METHOD

    # 1. Enumerate observed scenarios
    valid_scenarios, skipped_scenarios, candidate_meta = enumerate_scenarios(
        district=district,
        season=season,
        crops=crops,
        irrigation_type=irrigation_type
    )

    evaluated_scenarios: List[Dict[str, Any]] = []

    for sc in valid_scenarios:
        crop = sc.crop
        dist = sc.district
        seas = sc.season
        irr = sc.irrigation_type
        scenario_id = f"{crop}_{dist}_{seas}_{irr}".replace(" ", "_")

        not_supported_messages: List[str] = []

        # 2. Trace Predicted Cost from cost_tool
        # Set Year_Start = reference_year (default 2026), flag extrapolated_year
        is_extrapolated = (reference_year > MODEL_TRAINING_END_YEAR)
        cost_res = predict_cost(
            crop=crop,
            district=dist,
            season=seas,
            area_acres=area_acres,
            irrigation_type=irr,
            reference_year=reference_year,
            usd_lkr_rate=usd_lkr_rate
        )

        if cost_res.get("status") == "error":
            pred_cost = None
            pred_cost_lo = None
            pred_cost_hi = None
            typical_cost_estimate_lkr = None
            cost_reading_note = None
            cost_draw_centre_note = None
            break_even_price_adjusted_lkr_kg = None
            break_even_gap_adjusted_lkr_kg = None
            break_even_gap_adjusted_explanation = "Cost prediction error; break-even is not computable."
            cost_details = {"status": "error", "message": cost_res.get("message")}
            not_supported_messages.append(f"Cost prediction failed: {cost_res.get('message')}")
        else:
            economic_cost_total = float(cost_res["total_cost_lkr"])
            economic_cost_ac = float(cost_res["cost_per_acre_lkr"])
            cost_bias = COST_BIAS_NOTE_TIER_A if sc.is_tier_a else COST_BIAS_NOTE_TIER_B
            typical_underestimate_pct = TYPICAL_COST_UNDERESTIMATE_PCT_TIER_A if sc.is_tier_a else TYPICAL_COST_UNDERESTIMATE_PCT_TIER_B
            typical_underestimate_n = TYPICAL_COST_UNDERESTIMATE_N_TIER_A if sc.is_tier_a else TYPICAL_COST_UNDERESTIMATE_N_TIER_B
            realized_cost_higher_pct = REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_A if sc.is_tier_a else REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_B
            realized_cost_higher_n = REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_A if sc.is_tier_a else REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_B
            realized_cost_note = REALIZED_COST_NOTE_TIER_A if sc.is_tier_a else REALIZED_COST_NOTE_TIER_B
            interval_coverage_note = INTERVAL_COVERAGE_NOTE_TIER_A if sc.is_tier_a else INTERVAL_COVERAGE_NOTE_TIER_B

            typ_mult = TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_A if sc.is_tier_a else TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_B
            cost_reading_note = COST_READING_NOTE_TIER_A if sc.is_tier_a else COST_READING_NOTE_TIER_B
            cost_draw_centre_note = COST_DRAW_CENTRE_NOTE_TIER_A if sc.is_tier_a else None
            typical_cost_estimate_lkr = round(economic_cost_total * typ_mult, 2)
            typical_cost_estimate_ac = round(economic_cost_ac * typ_mult, 2)

            cost_ref_cost = sc.cost_reference_cost_lkr
            cost_ref_year = sc.cost_reference_year
            cost_ref_stale = sc.cost_reference_year_stale

            cost_ratio_to_reference = None
            if cost_ref_stale:
                if cost_ref_year is not None:
                    cost_ratio_explanation = f"Latest survey cost is from {cost_ref_year} and is too old to compare."
                else:
                    cost_ratio_explanation = "No historical survey cost records available to compare."
            elif cost_ref_cost and cost_ref_cost > 0:
                cost_ratio_to_reference = round(economic_cost_ac / cost_ref_cost, 2)
                cost_ratio_explanation = (
                    f"Predicted 2026 economic cost (Rs {economic_cost_ac:,.2f}/ac) is {cost_ratio_to_reference:.2f}x of "
                    f"{cost_ref_year} realized survey cost (Rs {cost_ref_cost:,.2f}/ac)."
                )
            else:
                cost_ratio_explanation = "Realized survey cost is missing or non-positive; ratio is not computable."

            if active_bias_correction:
                economic_cost_total = round(economic_cost_total / cost_bias, 2)
                economic_cost_ac = round(economic_cost_ac / cost_bias, 2)

            if USE_CONFORMAL_COST_INTERVALS:
                if active_use_recent_window:
                    mults = COST_CONFORMAL_INTERVAL_TIER_A_RECENT_3YR if sc.is_tier_a else COST_CONFORMAL_INTERVAL_TIER_B_RECENT_3YR
                    cal_window_desc = "rolling_3yr"
                else:
                    mults = COST_CONFORMAL_INTERVAL_TIER_A if sc.is_tier_a else COST_CONFORMAL_INTERVAL_TIER_B
                    cal_window_desc = "expanding"

                pred_cost_lo = round(economic_cost_total * mults[0], 2)
                pred_cost_hi = round(economic_cost_total * mults[1], 2)
                interval_desc = f"Recalibrated Conformal 80% Prediction Interval [{mults[0]:.3f}x - {mults[1]:.3f}x] (Tier {'A' if sc.is_tier_a else 'B'}, window: {cal_window_desc})"
            else:
                pred_cost_lo = float(cost_res["lower_range_lkr"])
                pred_cost_hi = float(cost_res["upper_range_lkr"])
                cal_window_desc = "fixed_sigma"
                interval_desc = "DOA Socio Economics and Planning Centre (SEPC) Cost of Cultivation Model (80% Prediction Interval)"

            # Compute approximate cash cost using crop's empirical cash-to-economic ratio
            cash_ratio = sc.cash_to_economic_ratio
            cash_cost_total = round(economic_cost_total * cash_ratio, 2)
            cash_cost_ac = round(economic_cost_ac * cash_ratio, 2)

            cost_details = {
                "economic_cost": {
                    "total_lkr": economic_cost_total,
                    "cost_per_acre_lkr": economic_cost_ac,
                    "lower_bound_lkr": pred_cost_lo,
                    "upper_bound_lkr": pred_cost_hi,
                    "interval_low": pred_cost_lo,
                    "interval_high": pred_cost_hi,
                    "typical_cost_estimate_lkr": typical_cost_estimate_lkr,
                    "typical_cost_estimate_per_acre_lkr": typical_cost_estimate_ac,
                    "cost_reading_note": cost_reading_note,
                    "cost_draw_centre_note": cost_draw_centre_note,
                    "typical_cost_underestimate_pct": typical_underestimate_pct,
                    "typical_cost_underestimate_n": typical_underestimate_n,
                    "realized_cost_higher_than_predicted_pct": realized_cost_higher_pct,
                    "realized_cost_higher_than_predicted_n": realized_cost_higher_n,
                    "realized_cost_note": realized_cost_note,
                    "interval_coverage_note": interval_coverage_note,
                    "cost_reference_year": cost_ref_year,
                    "cost_reference_cost_lkr": cost_ref_cost,
                    "cost_reference_year_stale": cost_ref_stale,
                    "cost_ratio_to_reference": cost_ratio_to_reference,
                    "cost_ratio_explanation": cost_ratio_explanation,
                    "confidence_level": 0.80,
                    "interval_type": "empirical_conformal" if USE_CONFORMAL_COST_INTERVALS else "fixed_sigma",
                    "interval_multipliers": list(mults) if USE_CONFORMAL_COST_INTERVALS else None,
                    "cost_bias_note": cost_bias,
                    "bias_corrected": bool(active_bias_correction),
                    "calibration_window": cal_window_desc,
                    "description": "Total Cost including imputed values for unpaid family labor, owned land rent, and draft power."
                },
                "cash_cost": {
                    "total_lkr": cash_cost_total,
                    "cost_per_acre_lkr": cash_cost_ac,
                    "cash_to_economic_ratio": cash_ratio,
                    "description": f"Approximate out-of-pocket operational cash cost (excluding imputed family labor/land) using empirical median ratio ({cash_ratio:.4f})."
                },
                "typical_cost_estimate_lkr": typical_cost_estimate_lkr,
                "cost_reading_note": cost_reading_note,
                "cost_draw_centre_note": cost_draw_centre_note,
                "year_start": reference_year,
                "configured_usd_lkr_rate": usd_lkr_rate,
                "prior_season_cost": "NaN (imputed baseline)",
                "source_field": "cost_tool.predict_cost",
                "source_model": interval_desc,
                "cost_components": cost_res["cost_components"]
            }
            pred_cost = economic_cost_total

        # 3. Trace Yield & Empirical Group Observations
        yield_kg = sc.yield_kg_ac
        yield_count = sc.yield_sample_count
        yield_samples = sc.yield_samples
        low_sample_yield = sc.low_sample_yield

        if yield_kg is None or yield_kg <= 0:
            yield_details = {
                "yield_kg_ac": None,
                "sample_count": yield_count,
                "status": "no_observed_yield",
                "low_sample": True,
                "source_field": "coc_model_ready.csv:Average_Yield_kg_ac",
                "notes": "No valid positive yield surveyed in Department of Agriculture records for this combination."
            }
            not_supported_messages.append(
                f"No empirical yield recorded in Department of Agriculture survey records for "
                f"({crop}, {dist}, {seas}, {irr}). Gross margin is not computable."
            )
        else:
            yield_details = {
                "yield_kg_ac": yield_kg,
                "sample_count": yield_count,
                "status": "observed",
                "low_sample": low_sample_yield,
                "source_field": "coc_model_ready.csv:Average_Yield_kg_ac",
                "notes": f"Empirical median across {yield_count} field survey observations (group N={len(yield_samples)})."
            }

        # Compute Break-Even Farm-Gate Price (Predicted Economic Cost per acre / Median Yield per acre)
        break_even_price = round(pred_cost / (yield_kg * area_acres), 2) if (yield_kg and yield_kg > 0 and pred_cost and pred_cost > 0) else None
        if cost_details and "status" not in cost_details:
            cost_details["break_even_price_lkr_kg"] = break_even_price

        # Compute Break-Even Gap and Precomputed Explanation with Stale Price Guard
        break_even_gap_lkr_kg = None
        if sc.latest_price_year_stale:
            break_even_gap_lkr_kg = None
            if sc.latest_observed_price_year is not None:
                break_even_gap_explanation = f"Latest survey price is from {sc.latest_observed_price_year} and is too old to compare."
            else:
                break_even_gap_explanation = "No historical survey price available to compare."
        elif break_even_price is not None and sc.latest_observed_farm_gate_price is not None:
            break_even_gap_lkr_kg = round(break_even_price - sc.latest_observed_farm_gate_price, 2)
            if break_even_gap_lkr_kg > 0:
                pct = (break_even_gap_lkr_kg / sc.latest_observed_farm_gate_price) * 100.0 if sc.latest_observed_farm_gate_price > 0 else 0.0
                break_even_gap_explanation = (
                    f"Break-even price (Rs {break_even_price:,.2f}/kg) exceeds latest observed farm-gate price "
                    f"(Rs {sc.latest_observed_farm_gate_price:,.2f}/kg) by Rs {break_even_gap_lkr_kg:,.2f}/kg (+{pct:.1f}%); "
                    f"local market price does not cover predicted full economic production costs."
                )
            elif break_even_gap_lkr_kg < 0:
                abs_gap = abs(break_even_gap_lkr_kg)
                pct = (abs_gap / break_even_price) * 100.0 if break_even_price > 0 else 0.0
                break_even_gap_explanation = (
                    f"Latest observed farm-gate price (Rs {sc.latest_observed_farm_gate_price:,.2f}/kg) exceeds break-even price "
                    f"(Rs {break_even_price:,.2f}/kg) by Rs {abs_gap:,.2f}/kg (+{pct:.1f}%); "
                    f"local market price covers predicted full economic production costs."
                )
            else:
                break_even_gap_explanation = "Break-even price exactly matches latest observed farm-gate price."
        else:
            break_even_gap_explanation = "Break-even gap is not computable due to missing yield or price observations."

        # Compute Adjusted Break-Even Price (Typical Cost Estimate / Median Yield per acre)
        break_even_price_adjusted_lkr_kg = (
            round(typical_cost_estimate_lkr / (yield_kg * area_acres), 2)
            if (yield_kg and yield_kg > 0 and typical_cost_estimate_lkr and typical_cost_estimate_lkr > 0)
            else None
        )
        if cost_details and "status" not in cost_details:
            cost_details["break_even_price_adjusted_lkr_kg"] = break_even_price_adjusted_lkr_kg

        # Compute Adjusted Break-Even Gap and Precomputed Explanation with Stale Price Guard
        break_even_gap_adjusted_lkr_kg = None
        if sc.latest_price_year_stale:
            break_even_gap_adjusted_lkr_kg = None
            if sc.latest_observed_price_year is not None:
                break_even_gap_adjusted_explanation = f"Latest survey price is from {sc.latest_observed_price_year} and is too old to compare."
            else:
                break_even_gap_adjusted_explanation = "No historical survey price available to compare."
        elif break_even_price_adjusted_lkr_kg is not None and sc.latest_observed_farm_gate_price is not None:
            break_even_gap_adjusted_lkr_kg = round(break_even_price_adjusted_lkr_kg - sc.latest_observed_farm_gate_price, 2)
            if break_even_gap_adjusted_lkr_kg > 0:
                pct = (break_even_gap_adjusted_lkr_kg / sc.latest_observed_farm_gate_price) * 100.0 if sc.latest_observed_farm_gate_price > 0 else 0.0
                break_even_gap_adjusted_explanation = (
                    f"Adjusted break-even price (Rs {break_even_price_adjusted_lkr_kg:,.2f}/kg) exceeds latest observed farm-gate price "
                    f"(Rs {sc.latest_observed_farm_gate_price:,.2f}/kg) by Rs {break_even_gap_adjusted_lkr_kg:,.2f}/kg (+{pct:.1f}%); "
                    f"local market price does not cover typical full economic production costs."
                )
            elif break_even_gap_adjusted_lkr_kg < 0:
                abs_gap = abs(break_even_gap_adjusted_lkr_kg)
                pct = (abs_gap / break_even_price_adjusted_lkr_kg) * 100.0 if break_even_price_adjusted_lkr_kg > 0 else 0.0
                break_even_gap_adjusted_explanation = (
                    f"Latest observed farm-gate price (Rs {sc.latest_observed_farm_gate_price:,.2f}/kg) exceeds adjusted break-even price "
                    f"(Rs {break_even_price_adjusted_lkr_kg:,.2f}/kg) by Rs {abs_gap:,.2f}/kg (+{pct:.1f}%); "
                    f"local market price covers typical full economic production costs."
                )
            else:
                break_even_gap_adjusted_explanation = "Adjusted break-even price exactly matches latest observed farm-gate price."
        else:
            break_even_gap_adjusted_explanation = "Adjusted break-even gap is not computable due to missing yield or price observations."

        # 4. Trace Price & Revenue Basis (Tier A vs Tier B)
        is_tier_a = sc.is_tier_a
        price_details = None
        price_val = None
        price_lo = None
        price_hi = None
        price_source_type = None
        stale_price_flag = None
        price_years_used: List[int] = []
        price_year_stale: bool = False
        revenue_basis = None
        farm_gate_details = None
        farm_share_samples = None

        if is_tier_a:
            # ================= Tier A (9 Commercial Vegetables) =================
            revenue_basis = "farm_gate_adjusted"
            commodity_name = to_price_vegetable(crop)

            # Determine whether harvest falls beyond 12-week horizon
            use_historical = False
            target_month = sc.target_harvest_month

            if sc.harvest_window and target_month is not None:
                delta = target_month - 8  # Relative to anchor month 8 (August)
                if delta < 0:
                    delta += 12
                if delta > 3:  # Beyond 12 weeks
                    use_historical = True

            if use_historical:
                hist_p = _HIST_PRICES.get_historical_price(commodity_name, month=target_month, season=seas)
                if hist_p:
                    price_val = hist_p["point_estimate_lkr"]
                    price_lo = hist_p["lower_range_lkr"]
                    price_hi = hist_p["upper_range_lkr"]
                    price_source_type = "historical_seasonal_average"
                    stale_price_flag = False
                    price_years_used = hist_p.get("price_years_used", SEASONAL_BASELINE_YEARS)
                    price_year_stale = False
                    price_details = {
                        "commodity_name": commodity_name,
                        "point_estimate_lkr": price_val,
                        "lower_bound_lkr": price_lo,
                        "upper_bound_lkr": price_hi,
                        "price_source_type": "historical_seasonal_average",
                        "horizon_weeks": None,
                        "target_date": f"Historical Month {target_month}",
                        "model_used": f"4-Year Historical Seasonal Average (seasonal_mean_4yr: {min(SEASONAL_BASELINE_YEARS)}-{max(SEASONAL_BASELINE_YEARS)})",
                        "source_field": hist_p["source"],
                        "price_years_used": price_years_used,
                        "price_year_stale": False,
                        "yield_price_fallback_to_crop_district": sc.yield_price_fallback_to_crop_district,
                        "latest_observed_farm_gate_price": sc.latest_observed_farm_gate_price,
                        "latest_observed_price_year": sc.latest_observed_price_year,
                        "note": "Harvest window falls beyond 12-week forecasting horizon. 4-year seasonal average applied (seasonal_mean_4yr)."
                    }
            else:
                # Use ML price forecaster
                h_eff = horizon_weeks if horizon_weeks in [1, 4, 8, 12] else 12
                fc_res = forecast_price(crop=crop, harvest_month=9, horizon_weeks=h_eff)
                if fc_res.get("status") == "success":
                    price_val = float(fc_res["point_estimate_lkr"])
                    price_lo = float(fc_res["lower_range_lkr"])
                    price_hi = float(fc_res["upper_range_lkr"])
                    price_source_type = f"model_forecast (h={h_eff})"
                    # Mark stale_price = True for h in [1, 4, 8] (target dates in past relative to 2026-10-21)
                    stale_price_flag = (h_eff in [1, 4, 8])
                    price_years_used = [reference_year]
                    price_year_stale = False
                    price_details = {
                        "commodity_name": fc_res["commodity_name"],
                        "point_estimate_lkr": price_val,
                        "lower_bound_lkr": price_lo,
                        "upper_bound_lkr": price_hi,
                        "price_source_type": f"model_forecast (h={h_eff})",
                        "horizon_weeks": h_eff,
                        "target_date": fc_res["target_date"],
                        "model_used": fc_res["model_used"],
                        "source_field": fc_res["source"],
                        "price_years_used": price_years_used,
                        "price_year_stale": False,
                        "yield_price_fallback_to_crop_district": sc.yield_price_fallback_to_crop_district,
                        "latest_observed_farm_gate_price": sc.latest_observed_farm_gate_price,
                        "latest_observed_price_year": sc.latest_observed_price_year,
                        "note": "Active forward forecast" if not stale_price_flag else "Historical evaluation horizon (stale relative to today)"
                    }
                else:
                    not_supported_messages.append(f"Price forecast failed: {fc_res.get('message')}")

            # Farm share transmission for Tier A
            f_share = sc.farm_share_pct
            f_share_n = sc.farm_share_sample_count
            farm_share_samples = _REPO.get_farm_share_rows(crop)
            eff_farm_price = round(price_val * (f_share / 100.0), 2) if (price_val and f_share) else price_val

            # Farm share stress test with recent survey data (>= 2024)
            rec_fs = TIER_A_FARM_SHARE_RECENT.get(crop, {"n": 0, "median_share_pct": None, "low_evidence": True})
            farm_share_recent_median = rec_fs["median_share_pct"]
            farm_share_recent_n = rec_fs["n"]
            farm_share_recent_low_evidence = rec_fs["low_evidence"]

            stress_margin_p50 = None
            if active_profit_display_tier_a == "scenario":
                if farm_share_recent_median is not None and pred_cost is not None and yield_kg is not None and yield_kg > 0 and price_val is not None:
                    stress_res = simulate_margin_uncertainty(
                        predicted_cost=pred_cost,
                        cost_lower=pred_cost_lo,
                        cost_upper=pred_cost_hi,
                        price_point=price_val,
                        price_lower=price_lo,
                        price_upper=price_hi,
                        price_samples=None,
                        yield_point=yield_kg,
                        yield_samples=yield_samples,
                        farm_share_samples=[farm_share_recent_median],
                        farm_share_point=farm_share_recent_median,
                        area_acres=area_acres,
                        is_tier_a=True,
                        n_simulations=n_simulations,
                        seed=seed,
                        cost_draw_method=active_cost_draw_method,
                        tier_residuals=CALIBRATION_LOG_RESIDUALS_TIER_A
                    )
                    stress_margin_p50 = stress_res["p50_margin_lkr"]

            farm_gate_details = {
                "farm_share_pct": f_share,
                "farm_share_sample_count": f_share_n,
                "low_sample_farm_share": sc.low_sample_farm_share,
                "farm_share_recent_median": farm_share_recent_median,
                "farm_share_recent_n": farm_share_recent_n,
                "stress_margin_p50": stress_margin_p50,
                "low_evidence": farm_share_recent_low_evidence,
                "effective_farm_price_lkr_kg": eff_farm_price,
                "source_field": f"profit_engine/joined_cost_price.csv:farm_share_of_retail_pct (N={f_share_n})"
            }

        else:
            farm_share_recent_median = None
            farm_share_recent_n = None
            stress_margin_p50 = None
            farm_share_recent_low_evidence = False
            # ================= Tier B (Field Crops, Grains, Tubers) =================
            revenue_basis = "historical_farm_gate_median"
            price_source_type = "historical_farm_gate_median"
            stale_price_flag = False

            tier_b_price = sc.tier_b_farm_gate_median
            tier_b_n = sc.tier_b_sample_count
            tier_b_years = sc.tier_b_survey_years_count
            fewer_than_3_yrs = sc.tier_b_fewer_than_3_years
            price_years_used = sc.price_years_used
            price_year_stale = sc.price_year_stale

            if tier_b_price is not None and tier_b_price > 0:
                price_val = tier_b_price
                price_lo = round(tier_b_price * 0.85, 2)
                price_hi = round(tier_b_price * 1.15, 2)
                price_details = {
                    "commodity_name": crop,
                    "point_estimate_lkr": price_val,
                    "lower_bound_lkr": price_lo,
                    "upper_bound_lkr": price_hi,
                    "price_source_type": "historical_farm_gate_median",
                    "horizon_weeks": None,
                    "target_date": f"Survey Years {price_years_used}",
                    "model_used": "DOA Survey Price_of_Produce Median (Paired Row History)",
                    "source_field": f"coc_model_ready.csv:Price_of_Produce (N={tier_b_n}, years={price_years_used})",
                    "price_years_used": price_years_used,
                    "price_year_stale": price_year_stale,
                    "yield_price_fallback_to_crop_district": sc.yield_price_fallback_to_crop_district,
                    "recent_survey_rows_ge_2023_count": sc.recent_survey_rows_ge_2023_count,
                    "latest_observed_farm_gate_price": sc.latest_observed_farm_gate_price,
                    "latest_observed_price_year": sc.latest_observed_price_year,
                    "low_sample": (tier_b_n < 8),
                    "fewer_than_3_years_data": fewer_than_3_yrs,
                    "note": (
                        f"Tier B farm-gate price from survey years {price_years_used}."
                        if not price_year_stale
                        else f"STALE PRICE: Fewer than {TIER_B_MIN_RECENT_COUNT} survey rows from {TIER_B_MIN_RECENCY_YEAR} or later (found {sc.recent_survey_rows_ge_2023_count})."
                    )
                }
                eff_farm_price = price_val

                if price_year_stale:
                    not_supported_messages.append(
                        f"Tier B farm-gate price survey history for ({crop}, {dist}) is stale "
                        f"(found {sc.recent_survey_rows_ge_2023_count} rows >= {TIER_B_MIN_RECENCY_YEAR}, minimum required: {TIER_B_MIN_RECENT_COUNT}). "
                        f"Gross margin is marked not computable."
                    )
            else:
                not_supported_messages.append(
                    f"Crop '{crop}' in district '{dist}' has no historical Price_of_Produce survey records. "
                    f"Revenue and gross margin are not computable."
                )
                eff_farm_price = None

        # 5. Expected Revenue Calculation
        revenue_details = None
        expected_revenue = None

        if eff_farm_price is not None and yield_kg is not None:
            expected_revenue = round(yield_kg * eff_farm_price * area_acres, 2)
            revenue_details = {
                "expected_revenue_lkr": expected_revenue,
                "revenue_basis": revenue_basis,
                "effective_price_lkr_kg": eff_farm_price,
                "source_field": f"Yield ({yield_kg} kg/ac) x Effective Price ({eff_farm_price} Rs/kg) x {area_acres} ac"
            }

        # 6. Gross Margin & Monte Carlo Uncertainty Propagation
        margin_details = None
        validation_note: Optional[str] = None
        if yield_kg is None or yield_kg <= 0:
            margin_details = {
                "margin_status": "not_computable",
                "point_gross_margin_lkr": None,
                "expected_gross_margin_lkr": None,
                "p10_margin_lkr": None,
                "p50_margin_lkr": None,
                "p90_margin_lkr": None,
                "prob_negative_margin": None,
                "std_margin_lkr": None,
                "simulation_runs": None,
                "seed": None,
                "source_field": "Missing empirical yield data",
                "reason": "no_observed_yield"
            }
        elif not is_tier_a and price_year_stale:
            margin_details = {
                "margin_status": "not_computable",
                "point_gross_margin_lkr": None,
                "expected_gross_margin_lkr": None,
                "p10_margin_lkr": None,
                "p50_margin_lkr": None,
                "p90_margin_lkr": None,
                "prob_negative_margin": None,
                "std_margin_lkr": None,
                "simulation_runs": None,
                "seed": None,
                "source_field": "Tier B recency guard",
                "reason": f"price_year_stale: survey rows from {TIER_B_MIN_RECENCY_YEAR} or later count ({sc.recent_survey_rows_ge_2023_count}) is below required minimum ({TIER_B_MIN_RECENT_COUNT})."
            }
        elif expected_revenue is None or pred_cost is None:
            margin_details = {
                "margin_status": "not_computable",
                "point_gross_margin_lkr": None,
                "expected_gross_margin_lkr": None,
                "p10_margin_lkr": None,
                "p50_margin_lkr": None,
                "p90_margin_lkr": None,
                "prob_negative_margin": None,
                "std_margin_lkr": None,
                "simulation_runs": None,
                "seed": None,
                "source_field": "Missing revenue or cost data",
                "reason": "Missing revenue or cost data"
            }
        elif not is_tier_a and not active_profit_display_tier_b:
            validation_note = None
            # Conservative Policy: Withhold margin percentiles and profit ranking for Tier B
            margin_details = {
                "margin_status": "cost_only",
                "point_gross_margin_lkr": None,
                "expected_gross_margin_lkr": None,
                "p10_margin_lkr": None,
                "p50_margin_lkr": None,
                "p90_margin_lkr": None,
                "prob_negative_margin": None,
                "std_margin_lkr": None,
                "simulation_runs": None,
                "seed": None,
                "cost_draw_method": active_cost_draw_method,
                "source_field": "PROFIT_DISPLAY_TIER_B is False (Cost-Only Policy)",
                "reason": (
                    "PROFIT_DISPLAY_TIER_B is False. Field crops and grains rely on historical survey farm-gate prices that have "
                    "not been indexed to post-devaluation market inflation. Cultivation cost, cash cost, and break-even price are provided, "
                    "but margin percentiles and profit rankings are withheld to prevent misleading smallholders."
                ),
                "validation_note": None
            }
        elif is_tier_a and active_profit_display_tier_a == "reference_only":
            validation_note = None
            margin_details = {
                "margin_status": "reference_only",
                "point_gross_margin_lkr": None,
                "expected_gross_margin_lkr": None,
                "p10_margin_lkr": None,
                "p50_margin_lkr": None,
                "p90_margin_lkr": None,
                "prob_negative_margin": None,
                "std_margin_lkr": None,
                "simulation_runs": None,
                "seed": None,
                "cost_draw_method": active_cost_draw_method,
                "source_field": "PROFIT_DISPLAY_TIER_A is 'reference_only'",
                "reason": (
                    "PROFIT_DISPLAY_TIER_A is 'reference_only'. Simulated margins are withheld from assistant-facing output "
                    "because backtesting showed model-predicted margins were not validated over simple historical baselines "
                    "(predicted loss probability 47.7% vs realized 5.1%). Smallholders should reference latest actual survey margins "
                    "(reference_margin_latest_lkr), break-even prices, and cost benchmarking."
                ),
                "validation_note": None
            }
        else:
            validation_note = TIER_A_SCENARIO_VALIDATION_NOTE if is_tier_a else None
            point_margin = round(expected_revenue - pred_cost, 2)
            tier_b_prices = _REPO.get_tier_b_price_info(crop, dist).get("samples", []) if not is_tier_a else None

            mc_res = simulate_margin_uncertainty(
                predicted_cost=pred_cost,
                cost_lower=pred_cost_lo,
                cost_upper=pred_cost_hi,
                price_point=price_val,
                price_lower=price_lo,
                price_upper=price_hi,
                price_samples=tier_b_prices,
                yield_point=yield_kg,
                yield_samples=yield_samples,
                farm_share_samples=farm_share_samples,
                farm_share_point=sc.farm_share_pct,
                paired_rows=sc.paired_survey_rows if not is_tier_a else None,
                area_acres=area_acres,
                is_tier_a=is_tier_a,
                n_simulations=n_simulations,
                seed=seed,
                cost_draw_method=active_cost_draw_method,
                tier_residuals=CALIBRATION_LOG_RESIDUALS_TIER_A if is_tier_a else CALIBRATION_LOG_RESIDUALS_TIER_B
            )
            margin_details = {
                "margin_status": "computable",
                "point_gross_margin_lkr": point_margin,
                "expected_gross_margin_lkr": mc_res["expected_margin_lkr"],
                "p10_margin_lkr": mc_res["p10_margin_lkr"],
                "p50_margin_lkr": mc_res["p50_margin_lkr"],
                "p90_margin_lkr": mc_res["p90_margin_lkr"],
                "prob_negative_margin": mc_res["prob_negative_margin"],
                "std_margin_lkr": mc_res["std_margin_lkr"],
                "simulation_runs": n_simulations,
                "seed": seed,
                "cost_draw_method": mc_res.get("cost_draw_method", active_cost_draw_method),
                "source_field": "Monte Carlo Engine (Paired Empirical Rows for Tier B, Conformal x Farm-Share for Tier A)",
                "validation_note": validation_note
            }

        # 7. Flags
        # Carry model low_confidence flag and check sample sizes
        low_sample_overall = (low_sample_yield or (crop in LOW_SAMPLE_CROPS) or sc.low_sample_farm_share or (not is_tier_a and sc.tier_b_sample_count < 8))
        is_low_conf = low_sample_overall or (price_val and price_lo and price_hi and ((price_hi - price_lo) / price_val) > 0.60)

        flags = {
            "low_confidence": bool(is_low_conf),
            "stale_price": stale_price_flag,
            "extrapolated_year": is_extrapolated,
            "low_sample": bool(low_sample_overall),
            "price_source_type": price_source_type,
            "price_year_stale": bool(price_year_stale if not is_tier_a else False),
            "yield_price_fallback_to_crop_district": bool(sc.yield_price_fallback_to_crop_district),
            "price_years_used": price_years_used,
            "latest_price_year_stale": bool(sc.latest_price_year_stale),
            "cost_reference_year_stale": bool(sc.cost_reference_year_stale),
            "reference_margin_stale": bool(sc.reference_margin_stale),
            "reference_margin_low_sample": bool(sc.reference_margin_low_sample)
        }

        # 8. Dual Irrigation Comparison (if counterpart observed)
        irr_comparison = None
        if sc.irrigation_counterpart_available:
            counterpart = "Rainfed" if irr == "Irrigated" else "Irrigated"
            counterpart_yield_info = _REPO.get_yield_info(crop, dist, seas, counterpart)
            irr_comparison = {
                "current_regime": irr,
                "counterpart_regime": counterpart,
                "yield_difference_kg_ac": round(yield_kg - (counterpart_yield_info["yield_kg_ac"] or yield_kg), 1) if yield_kg else None,
                "status": "Both regimes observed in Department of Agriculture survey records."
            }

        backtest_caveat = TIER_A_BACKTEST_CAVEATS.get(crop) if is_tier_a else None

        # Low-evidence flag
        if is_tier_a:
            low_evidence_flag = bool((crop in ["Capsicum", "Pumpkin", "Bitter Gourd"]) or (farm_share_recent_n is not None and farm_share_recent_n < 3))
        else:
            low_evidence_flag = bool(sc.tier_b_sample_count < 3)

        scenario_record = {
            "scenario_id": scenario_id,
            "crop": crop,
            "district": dist,
            "season": seas,
            "irrigation_type": irr,
            "area_acres": area_acres,
            "tier": "Tier A (Commercial Vegetable)" if is_tier_a else "Tier B (Field Crop/Grain/Tuber)",
            "backtest_caveat": backtest_caveat,
            "low_evidence": low_evidence_flag,
            "latest_price_year_stale": sc.latest_price_year_stale,
            "cost_reference_year_stale": sc.cost_reference_year_stale,
            "cost_reference_year": sc.cost_reference_year,
            "cost_reference_cost_lkr": sc.cost_reference_cost_lkr,
            "cost_ratio_to_reference": cost_ratio_to_reference,
            "cost_ratio_explanation": cost_ratio_explanation,
            "typical_cost_underestimate_pct": typical_underestimate_pct,
            "typical_cost_underestimate_n": typical_underestimate_n,
            "realized_cost_higher_than_predicted_pct": realized_cost_higher_pct,
            "realized_cost_higher_than_predicted_n": realized_cost_higher_n,
            "realized_cost_note": realized_cost_note,
            "interval_coverage_note": interval_coverage_note,
            "interval_low": pred_cost_lo,
            "interval_high": pred_cost_hi,
            "typical_cost_estimate_lkr": typical_cost_estimate_lkr,
            "cost_reading_note": cost_reading_note,
            "cost_draw_centre_note": cost_draw_centre_note,
            "break_even_price_adjusted_lkr_kg": break_even_price_adjusted_lkr_kg,
            "break_even_gap_adjusted_lkr_kg": break_even_gap_adjusted_lkr_kg,
            "break_even_gap_adjusted_explanation": break_even_gap_adjusted_explanation,
            "cost_draw_method": active_cost_draw_method,
            "break_even_gap_lkr_kg": break_even_gap_lkr_kg,
            "break_even_gap_explanation": break_even_gap_explanation,
            "farm_share_recent_median": farm_share_recent_median,
            "farm_share_recent_n": farm_share_recent_n,
            "stress_margin_p50": stress_margin_p50,
            "reference_margin_latest_lkr": sc.reference_margin_latest_lkr,
            "reference_margin_year": sc.reference_margin_year,
            "reference_margin_n": sc.reference_margin_n,
            "reference_margin_note": sc.reference_margin_note,
            "reference_margin_explanation": sc.reference_margin_explanation,
            "reference_margin_stale": sc.reference_margin_stale,
            "reference_margin_low_sample": sc.reference_margin_low_sample,
            "not_rankable_reason": None,
            "validation_note": validation_note,
            "harvest_window": sc.harvest_window,
            "harvest_window_status": sc.harvest_window_status,
            "maturity_data": sc.maturity_data,
            "irrigation_lever": {
                "status": sc.irrigation_lever_status,
                "counterpart_available": sc.irrigation_counterpart_available,
                "comparison": irr_comparison
            },
            "flags": flags,
            "predicted_cost": cost_details,
            "break_even_price_lkr_kg": break_even_price,
            "latest_observed_farm_gate_price": sc.latest_observed_farm_gate_price,
            "latest_observed_price_year": sc.latest_observed_price_year,
            "yield": yield_details,
            "price": price_details,
            "farm_gate_ratio": farm_gate_details,
            "revenue": revenue_details,
            "gross_margin": margin_details,
            "not_supported_messages": not_supported_messages
        }
        evaluated_scenarios.append(scenario_record)

    # 9. Deterministic Ranking & Separation into `ranked` and `not_rankable`
    # Candidates for ranking must have a non-stale reference margin and not be low-sample
    rankable_candidates = []
    not_rankable_scenarios = []

    for s in evaluated_scenarios:
        if s.get("reference_margin_latest_lkr") is None:
            s["rank"] = None
            s["ranking_basis"] = "not_ranked"
            s["not_rankable_reason"] = "no reference margin"
            not_rankable_scenarios.append(s)
        elif s.get("reference_margin_low_sample"):
            s["rank"] = None
            s["ranking_basis"] = "not_ranked"
            s["not_rankable_reason"] = "low reference sample"
            not_rankable_scenarios.append(s)
        else:
            rankable_candidates.append(s)

    # Reference-year comparability:
    # Only group scenarios whose reference_margin_year values are equal or differ by at most 1 (|y1 - y2| <= 1).
    # Scenarios outside the most common year window go into not_rankable with reason "reference years differ".
    reference_years_used = []
    ranked = []

    if rankable_candidates:
        candidate_years = [s["reference_margin_year"] for s in rankable_candidates if s.get("reference_margin_year") is not None]
        unique_years = sorted(list(set(candidate_years)))

        # Possible 1-year windows [w, w+1]
        all_possible_windows = set()
        for y in unique_years:
            all_possible_windows.add((y - 1, y))
            all_possible_windows.add((y, y + 1))
            all_possible_windows.add((y, y))

        best_window = None
        best_count = -1
        best_max_year = -1

        for w_start, w_end in sorted(all_possible_windows, key=lambda w: (w[1], w[0]), reverse=True):
            count = sum(1 for y in candidate_years if w_start <= y <= w_end)
            if count > best_count:
                best_count = count
                best_window = (w_start, w_end)
                best_max_year = w_end
            elif count == best_count and count > 0:
                # Break ties towards more recent window
                if w_end > best_max_year or (w_end == best_max_year and w_start > best_window[0]):
                    best_window = (w_start, w_end)
                    best_max_year = w_end

        if best_window is not None:
            w_start, w_end = best_window
            for s in rankable_candidates:
                yr = s.get("reference_margin_year")
                if yr is not None and w_start <= yr <= w_end:
                    ranked.append(s)
                else:
                    s["rank"] = None
                    s["ranking_basis"] = "not_ranked"
                    s["not_rankable_reason"] = "reference years differ"
                    not_rankable_scenarios.append(s)

    # Sort ranked list descending by reference_margin_latest_lkr
    ranked.sort(key=lambda x: x["reference_margin_latest_lkr"], reverse=True)
    for idx, s in enumerate(ranked, 1):
        s["rank"] = idx
        s["ranking_basis"] = "latest_survey_margin_comparable_farms"
        s["not_rankable_reason"] = None

    if ranked:
        reference_years_used = sorted(list(set(s["reference_margin_year"] for s in ranked if s.get("reference_margin_year") is not None)))
    else:
        reference_years_used = []

    return {
        "status": "success",
        "ranking_validated": RANKING_VALIDATED,
        "ranking_validated_reason": RANKING_VALIDATED_REASON,
        "reference_years_used": reference_years_used,
        "summary": {
            "total_evaluated_scenarios": len(evaluated_scenarios),
            "ranked_count": len(ranked),
            "not_rankable_count": len(not_rankable_scenarios),
            "reference_years_used": reference_years_used,
            "reference_margin_scenarios_count": len([s for s in evaluated_scenarios if s.get("reference_margin_latest_lkr") is not None]),
            "computable_scenarios_count": len([s for s in evaluated_scenarios if s["gross_margin"]["margin_status"] == "computable"]),
            "cost_only_scenarios_count": len([s for s in evaluated_scenarios if s["gross_margin"]["margin_status"] == "cost_only"]),
            "reference_only_scenarios_count": len([s for s in evaluated_scenarios if s["gross_margin"]["margin_status"] == "reference_only"]),
            "not_computable_scenarios_count": len([s for s in evaluated_scenarios if s["gross_margin"]["margin_status"] == "not_computable"]),
            "skipped_scenarios_count": len(skipped_scenarios),
            "ranking_validated": RANKING_VALIDATED,
            "ranking_validated_reason": RANKING_VALIDATED_REASON
        },
        "query_parameters": {
            "district": district,
            "season": season,
            "crops": crops,
            "irrigation_type": irrigation_type,
            "area_acres": area_acres,
            "horizon_weeks": horizon_weeks,
            "reference_year": reference_year,
            "usd_lkr_rate": usd_lkr_rate,
            "monte_carlo_seed": seed,
            "monte_carlo_simulations": n_simulations,
            "use_recent_window": active_use_recent_window,
            "apply_bias_correction": active_bias_correction
        },
        "candidate_set": candidate_meta,
        "ranked": ranked,
        "not_rankable": not_rankable_scenarios,
        "ranked_scenarios": ranked,
        "not_rankable_scenarios": not_rankable_scenarios,
        "skipped_scenarios": [s.model_dump() for s in skipped_scenarios],
        "not_supported_levers": NOT_SUPPORTED_LEVERS,
        "policy_rules": {
            "llm_policy": "Zero LLM calls. Purely deterministic algorithmic optimization.",
            "unobserved_policy": "All unobserved combinations in coc_model_ready.csv are excluded and recorded in skipped_scenarios.",
            "unspecified_irrigation_policy": "Unspecified irrigation is treated as its own observational category and never presented as a management lever.",
            "dual_irrigation_policy": "Irrigated vs Rainfed compared only where both regimes were observed for the same crop/district/season.",
            "price_source_policy": "Tier A: model_forecast or historical_seasonal_average. Tier B: median Price_of_Produce from recent 3 survey years.",
            "revenue_basis_policy": "Tier A: 'farm_gate_adjusted'. Tier B: 'historical_farm_gate_median'.",
            "uncertainty_policy": "Monte Carlo (N=5000, fixed seed) sampling log-normal cost, price, farm share, and empirical yield under conditional independence."
        }
    }
