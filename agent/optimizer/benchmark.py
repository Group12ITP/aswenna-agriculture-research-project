"""
Farmer Cultivation Cost Benchmark Tool (agent/optimizer/benchmark.py)
===================================================================
Benchmarks a farmer's reported cultivation expenditure against the Department of
Agriculture / SEPC leak-free ExtraTrees regression model's 80% prediction interval.
Determines whether expenditure is 'below', 'inside', or 'above' typical survey norms.
"""

from typing import Optional, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict

from agent.tools.cost_tool import predict_cost
from agent.tools.normalizer import normalize_crop, normalize_district, normalize_season
from agent.optimizer.scenarios import TIER_A_CROPS
from agent.optimizer.config import (
    USE_CONFORMAL_COST_INTERVALS,
    COST_CONFORMAL_INTERVAL_TIER_A,
    COST_CONFORMAL_INTERVAL_TIER_B,
    COST_CONFORMAL_INTERVAL_TIER_A_RECENT_3YR,
    COST_CONFORMAL_INTERVAL_TIER_B_RECENT_3YR,
    USE_RECENT_WINDOW_CALIBRATION,
    APPLY_COST_BIAS_CORRECTION,
    COST_BIAS_NOTE_TIER_A,
    TYPICAL_COST_UNDERESTIMATE_PCT_TIER_A,
    TYPICAL_COST_UNDERESTIMATE_PCT_TIER_B,
    TYPICAL_COST_UNDERESTIMATE_N_TIER_A,
    TYPICAL_COST_UNDERESTIMATE_N_TIER_B,
    REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_A,
    REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_B,
    REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_A,
    REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_B,
    REALIZED_COST_NOTE_TIER_A,
    REALIZED_COST_NOTE_TIER_B,
    TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_A,
    TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_B,
    COST_READING_NOTE_TIER_A,
    COST_READING_NOTE_TIER_B,
    INTERVAL_COVERAGE_NOTE_TIER_A,
    INTERVAL_COVERAGE_NOTE_TIER_B,
)


class CostBenchmarkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str = Field(..., description="Target agricultural crop (e.g. 'Tomato', 'Carrot', 'තක්කාලි')")
    district: str = Field(..., description="Agrarian district or project system (e.g. 'Badulla', 'Anuradhapura')")
    season: str = Field(..., description="Cultivation season: 'Maha' or 'Yala'")
    reported_cost: float = Field(..., gt=0.0, description="Farmer's reported cultivation expenditure per acre in LKR")
    area_acres: float = Field(1.0, gt=0.0, description="Cultivated area in acres")
    irrigation_type: Optional[str] = Field(None, description="Irrigation regime ('Irrigated', 'Rainfed')")
    reference_year: int = Field(2025, ge=2014, le=2030, description="Baseline projection year")
    usd_lkr_rate: float = Field(300.73, ge=50.0, le=1000.0, description="USD/LKR exchange rate")


class CostBenchmarkOutput(BaseModel):
    status: str = "success"
    crop: str
    district: str
    season: str
    irrigation_type: str
    area_acres: float
    reported_cost_per_acre_lkr: float
    predicted_cost_per_acre_lkr: float
    lower_bound_lkr: float
    upper_bound_lkr: float
    interval_low: float
    interval_high: float
    typical_cost_estimate_lkr: float
    typical_cost_per_acre_lkr: float
    interval_total_low_lkr: float
    interval_total_high_lkr: float
    interval_unit: str = "LKR/acre"
    cost_reading_note: str
    typical_cost_underestimate_pct: float
    typical_cost_underestimate_n: int
    realized_cost_higher_than_predicted_pct: float
    realized_cost_higher_than_predicted_n: int
    realized_cost_note: str
    interval_coverage_note: str
    bias_corrected: bool = False
    calibration_window: str = "expanding"
    confidence_level: float = 0.80
    classification: str = Field(..., description="'below', 'inside', or 'above'")
    delta_from_predicted_pct: float
    cost_breakdown_ratios: Dict[str, float]
    advice: str
    source: str = "DOA Socio Economics and Planning Centre (SEPC) Cost of Cultivation Model (80% Prediction Interval)"


def benchmark_cost(
    crop: str,
    district: str,
    season: str,
    reported_cost: float,
    area_acres: float = 1.0,
    irrigation_type: Optional[str] = None,
    reference_year: int = 2025,
    usd_lkr_rate: float = 300.73,
    use_conformal: Optional[bool] = None,
    use_recent_window: Optional[bool] = None,
    apply_bias_correction: Optional[bool] = None
) -> Dict[str, Any]:
    """
    Evaluates whether a farmer's reported cultivation expenditure per acre is
    below, inside, or above the predicted 80% empirical prediction interval.

    Parameters:
    - crop: Crop variety name (English, Sinhala, or common transliteration)
    - district: Agrarian district name
    - season: 'Maha' or 'Yala'
    - reported_cost: Farmer's reported expenditure in LKR/acre
    - area_acres: Farm size in acres (default 1.0)
    - irrigation_type: Optional irrigation regime
    - reference_year: Cost projection anchor year (default 2025)
    - usd_lkr_rate: USD/LKR rate (default 300.73)
    - use_conformal: Whether to use empirical conformal 80% interval (default: USE_CONFORMAL_COST_INTERVALS)

    Returns:
    - Structured classification dictionary or error object.
    """
    try:
        validated = CostBenchmarkInput(
            crop=crop,
            district=district,
            season=season,
            reported_cost=reported_cost,
            area_acres=area_acres,
            irrigation_type=irrigation_type,
            reference_year=reference_year,
            usd_lkr_rate=usd_lkr_rate
        )
    except Exception as e:
        return {
            "status": "error",
            "error_code": "VALIDATION_ERROR",
            "message": str(e)
        }

    # Invoke cost prediction tool
    cost_res = predict_cost(
        crop=validated.crop,
        district=validated.district,
        season=validated.season,
        area_acres=validated.area_acres,
        irrigation_type=validated.irrigation_type,
        reference_year=validated.reference_year,
        usd_lkr_rate=validated.usd_lkr_rate
    )

    if cost_res.get("status") == "error":
        return cost_res

    pred_cost_ac = float(cost_res["cost_per_acre_lkr"])
    canonical_crop = cost_res["crop"]
    is_tier_a = canonical_crop in TIER_A_CROPS

    active_use_conformal = USE_CONFORMAL_COST_INTERVALS if use_conformal is None else use_conformal
    active_use_recent_window = USE_RECENT_WINDOW_CALIBRATION if use_recent_window is None else use_recent_window
    active_bias_correction = APPLY_COST_BIAS_CORRECTION if apply_bias_correction is None else apply_bias_correction

    # Optional Bias Correction
    cost_bias = COST_BIAS_NOTE_TIER_A if is_tier_a else COST_BIAS_NOTE_TIER_B
    if active_bias_correction:
        pred_cost_ac = round(pred_cost_ac / cost_bias, 2)

    typical_underestimate_pct = TYPICAL_COST_UNDERESTIMATE_PCT_TIER_A if is_tier_a else TYPICAL_COST_UNDERESTIMATE_PCT_TIER_B
    typical_underestimate_n = TYPICAL_COST_UNDERESTIMATE_N_TIER_A if is_tier_a else TYPICAL_COST_UNDERESTIMATE_N_TIER_B
    realized_cost_higher_pct = REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_A if is_tier_a else REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_B
    realized_cost_higher_n = REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_A if is_tier_a else REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_B
    realized_cost_note = REALIZED_COST_NOTE_TIER_A if is_tier_a else REALIZED_COST_NOTE_TIER_B
    interval_coverage_note = INTERVAL_COVERAGE_NOTE_TIER_A if is_tier_a else INTERVAL_COVERAGE_NOTE_TIER_B

    if active_use_conformal:
        if active_use_recent_window:
            mults = COST_CONFORMAL_INTERVAL_TIER_A_RECENT_3YR if is_tier_a else COST_CONFORMAL_INTERVAL_TIER_B_RECENT_3YR
            cal_window_desc = "rolling_3yr"
        else:
            mults = COST_CONFORMAL_INTERVAL_TIER_A if is_tier_a else COST_CONFORMAL_INTERVAL_TIER_B
            cal_window_desc = "expanding"

        lower_bound = round(pred_cost_ac * mults[0], 2)
        upper_bound = round(pred_cost_ac * mults[1], 2)
        source_desc = f"Recalibrated Conformal 80% Prediction Interval [{mults[0]:.3f}x - {mults[1]:.3f}x] (Tier {'A' if is_tier_a else 'B'}, window: {cal_window_desc})"
    else:
        lower_bound = float(cost_res["lower_range_lkr"]) / validated.area_acres
        upper_bound = float(cost_res["upper_range_lkr"]) / validated.area_acres
        cal_window_desc = "fixed_sigma"
        source_desc = "DOA Socio Economics and Planning Centre (SEPC) Cost of Cultivation Model (80% Prediction Interval)"

    farmer_cost = float(validated.reported_cost)
    delta_pct = round(((farmer_cost - pred_cost_ac) / pred_cost_ac) * 100.0, 2)

    typ_mult = TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_A if is_tier_a else TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_B
    cost_reading_note = COST_READING_NOTE_TIER_A if is_tier_a else COST_READING_NOTE_TIER_B
    typical_cost_estimate_lkr = round(pred_cost_ac * typ_mult * validated.area_acres, 2)

    # Classification
    if farmer_cost < lower_bound:
        classification = "below"
        advice = (
            f"Reported cost (Rs {farmer_cost:,.2f}/ac) is below the lower 80% prediction bound "
            f"(Rs {lower_bound:,.2f}/ac). Reported expenditure is below the empirical benchmark range "
            f"for this crop, district, and season (causal reasons such as lower input intensity or differing farm practices are not tracked in survey data)."
        )
    elif farmer_cost > upper_bound:
        classification = "above"
        advice = (
            f"Reported cost (Rs {farmer_cost:,.2f}/ac) is above the upper 80% prediction bound "
            f"(Rs {upper_bound:,.2f}/ac). Check that the reported amount includes the same economic cost categories. "
            f"Survey data does not establish the cause of this difference or support input reductions."
        )
    else:
        classification = "inside"
        advice = (
            f"Reported cost (Rs {farmer_cost:,.2f}/ac) is inside the expected 80% prediction interval "
            f"[Rs {lower_bound:,.2f} - Rs {upper_bound:,.2f}/ac]. Expenditure aligns with empirical "
            f"Department of Agriculture smallholder survey benchmarks."
        )

    components = cost_res.get("cost_components", {})
    breakdown_ratios = {
        "labour_pct": components.get("labour_pct", 0.0),
        "material_pct": components.get("material_pct", 0.0),
        "machinery_pct": components.get("machinery_pct", 0.0),
    }

    output = CostBenchmarkOutput(
        crop=cost_res["crop"],
        district=cost_res["district"],
        season=cost_res["season"],
        irrigation_type=cost_res["irrigation_type"],
        area_acres=validated.area_acres,
        reported_cost_per_acre_lkr=farmer_cost,
        predicted_cost_per_acre_lkr=pred_cost_ac,
        lower_bound_lkr=lower_bound,
        upper_bound_lkr=upper_bound,
        interval_low=lower_bound,
        interval_high=upper_bound,
        typical_cost_estimate_lkr=typical_cost_estimate_lkr,
        typical_cost_per_acre_lkr=round(pred_cost_ac * typ_mult, 2),
        interval_total_low_lkr=round(lower_bound * validated.area_acres, 2),
        interval_total_high_lkr=round(upper_bound * validated.area_acres, 2),
        cost_reading_note=cost_reading_note,
        typical_cost_underestimate_pct=typical_underestimate_pct,
        typical_cost_underestimate_n=typical_underestimate_n,
        realized_cost_higher_than_predicted_pct=realized_cost_higher_pct,
        realized_cost_higher_than_predicted_n=realized_cost_higher_n,
        realized_cost_note=realized_cost_note,
        interval_coverage_note=interval_coverage_note,
        bias_corrected=bool(active_bias_correction),
        calibration_window=cal_window_desc,
        confidence_level=0.80,
        classification=classification,
        delta_from_predicted_pct=delta_pct,
        cost_breakdown_ratios=breakdown_ratios,
        advice=advice,
        source=source_desc
    )

    return output.model_dump()


# Backward-compatible alias
def benchmark_farmer_cost(
    crop: str,
    district: str,
    season: str,
    farmer_cost_per_acre: float,
    area_acres: float = 1.0,
    irrigation_type: Optional[str] = None,
    reference_year: int = 2025,
    usd_lkr_rate: float = 300.73
) -> Dict[str, Any]:
    return benchmark_cost(
        crop=crop,
        district=district,
        season=season,
        reported_cost=farmer_cost_per_acre,
        area_acres=area_acres,
        irrigation_type=irrigation_type,
        reference_year=reference_year,
        usd_lkr_rate=usd_lkr_rate
    )
