"""
Vegetable Price Forecasting Tool (agent/tools/price_tool.py)
============================================================
Forecasts weekly retail market prices for Sri Lankan vegetables
using the multi-horizon forecasting suite (Lasso, AutoARIMA, CatBoost, Transformer)
calibrated with split-conformal prediction intervals.
"""

import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any, List, Union, Tuple
from pydantic import BaseModel, Field, field_validator, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
PRICE_DIR = WORKSPACE_ROOT / "Price folder" / "veg_price_forecasting"

if str(PRICE_DIR) not in sys.path:
    sys.path.insert(0, str(PRICE_DIR))

from agent.tools.normalizer import normalize_crop, normalize_district, to_price_vegetable

_CACHED_SERVICE = None

def _get_forecaster_service():
    """Lazily load and cache ForecasterService."""
    global _CACHED_SERVICE
    if _CACHED_SERVICE is None:
        current_cwd = os.getcwd()
        try:
            os.chdir(PRICE_DIR)
            from backend.inference import get_service
            _CACHED_SERVICE = get_service()
        finally:
            os.chdir(current_cwd)
    return _CACHED_SERVICE


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class PriceForecastInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str = Field(..., description="Vegetable variety (e.g. 'Tomato', 'Carrot', 'Brinjal', 'වම්බටු')")
    harvest_month: Union[int, str] = Field(..., description="Target harvest month (e.g. 9, 'September', '2026-09') or forecast horizon")
    district: Optional[str] = Field(None, description="Optional agrarian district. Note: price forecasts are national retail benchmarks.")
    horizon_weeks: Optional[int] = Field(None, description="Direct forecast horizon in weeks: 1, 4, 8, or 12.")


class PriceForecastOutput(BaseModel):
    status: str = "success"
    crop: str
    commodity_name: str
    category: str
    point_estimate_lkr: float
    lower_range_lkr: Optional[float]
    upper_range_lkr: Optional[float]
    confidence_level: float = 0.80
    unit: str
    horizon_weeks: int
    base_date: str
    target_date: str
    model_used: str
    district_note: Optional[str] = None
    source: str = "Sri Lankan Market Vegetable Price Forecasting Pipeline (CBSL Weekly Bulletins 2017-2026)"


# =============================================================================
# HELPER: HARVEST MONTH TO HORIZON MAPPING
# =============================================================================

MONTH_NAMES = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12
}

def resolve_horizon(harvest_month: Union[int, str], explicit_horizon: Optional[int] = None) -> Tuple[Optional[int], Optional[str]]:
    """
    Maps harvest month or horizon input to standard horizons h in {1, 4, 8, 12}.
    Origin anchor is Week 464 (August 2026 / Month 8).
    """
    if explicit_horizon is not None:
        if explicit_horizon in [1, 4, 8, 12]:
            return explicit_horizon, None
        return None, f"Invalid horizon_weeks '{explicit_horizon}'. Supported horizons: 1, 4, 8, 12."

    # Parse month input
    target_month = None
    if isinstance(harvest_month, int):
        target_month = harvest_month
    elif isinstance(harvest_month, str):
        cleaned = harvest_month.strip().lower()
        if cleaned in ["1", "4", "8", "12"]:
            return int(cleaned), None
        if cleaned in MONTH_NAMES:
            target_month = MONTH_NAMES[cleaned]
        elif "-" in cleaned:
            parts = cleaned.split("-")
            for part in parts:
                if part.isdigit() and 1 <= int(part) <= 12:
                    target_month = int(part)
        elif cleaned.isdigit():
            target_month = int(cleaned)

    if target_month is None or not (1 <= target_month <= 12):
        return None, f"Could not parse harvest_month '{harvest_month}'. Expected month (1-12) or month name."

    # Relative to anchor month 8 (August 2026)
    delta_months = target_month - 8
    if delta_months < 0:
        delta_months += 12  # wrapped next calendar year

    if delta_months == 0:
        return 1, None
    elif delta_months == 1:
        return 4, None
    elif delta_months == 2:
        return 8, None
    elif delta_months == 3:
        return 12, None
    else:
        return None, (
            f"Target harvest month ({target_month}) is {delta_months} months ahead of model origin (August 2026). "
            f"This exceeds the price forecaster's maximum supported horizon of 12 weeks (~3 months, h in [1, 4, 8, 12])."
        )


# =============================================================================
# TOOL FUNCTION
# =============================================================================

def forecast_price(
    crop: str,
    harvest_month: Union[int, str],
    district: Optional[str] = None,
    horizon_weeks: Optional[int] = None
) -> Dict[str, Any]:
    """
    Forecasts expected market price and 80% conformal interval for a vegetable crop.

    Parameters:
    - crop: Vegetable crop name (e.g. 'Tomato', 'Carrot', 'තක්කාලි')
    - harvest_month: Expected harvest month (1-12, 'September', '2026-09')
    - district: Optional district (Note: market prices are national retail benchmarks)
    - horizon_weeks: Optional explicit horizon (1, 4, 8, or 12 weeks ahead)

    Returns structured price estimate and conformal interval in LKR/kg (or LKR/bunch).
    Returns clear error object if crop is not tracked or horizon exceeds 12 weeks.
    """
    # 1. Pydantic validation
    try:
        validated_input = PriceForecastInput(
            crop=crop,
            harvest_month=harvest_month,
            district=district,
            horizon_weeks=horizon_weeks
        )
    except Exception as e:
        return {
            "status": "error",
            "error_code": "VALIDATION_ERROR",
            "message": str(e)
        }

    # 2. Normalize Crop to Price Commodity Catalog
    commodity_name = to_price_vegetable(validated_input.crop)
    if not commodity_name:
        norm_crop = normalize_crop(validated_input.crop)
        return {
            "status": "error",
            "error_code": "NO_PRICE_MODEL_FOR_CROP",
            "message": (
                f"Crop '{crop}' is not tracked in the weekly market price forecasting pipeline. "
                f"The price model tracks 32 fresh vegetable varieties. Field crops like Black Gram, Kurakkan, "
                f"Paddy, and Maize have no retail bulletin price series."
            ),
            "details": {
                "requested_crop": crop,
                "normalized_crop": norm_crop
            }
        }

    # 3. Resolve Horizon
    h, err = resolve_horizon(validated_input.harvest_month, validated_input.horizon_weeks)
    if err or h is None:
        return {
            "status": "error",
            "error_code": "INVALID_HORIZON",
            "message": err,
            "details": {
                "harvest_month": harvest_month,
                "horizon_weeks": horizon_weeks,
                "supported_horizons_weeks": [1, 4, 8, 12]
            }
        }

    # 4. Handle District
    district_note = None
    if validated_input.district:
        canonical_district = normalize_district(validated_input.district)
        if not canonical_district:
            return {
                "status": "error",
                "error_code": "UNKNOWN_DISTRICT",
                "message": f"District '{district}' is not a recognized Sri Lankan district."
            }
        district_note = (
            f"Forecast requested for district '{canonical_district}'. Note: Vegetable market prices are "
            f"national retail benchmarks derived from Central Bank price bulletins and do not vary by district."
        )

    # 5. Call Forecaster Service
    try:
        svc = _get_forecaster_service()
        fc = svc.get_forecast(vegetable=commodity_name, horizon=h, model="selected")
        
        point_price = float(fc["point_forecast"])
        cat = fc["category"]
        unit = fc["unit"]
        target_date = fc["target_date"]
        base_date = fc["origin_date"]
        model_used = fc["model_used"]
        
        interval_80 = fc.get("interval_80")
        if interval_80:
            lo_80 = float(interval_80["lo"])
            hi_80 = float(interval_80["hi"])
        else:
            lo_80 = None
            hi_80 = None

    except Exception as e:
        return {
            "status": "error",
            "error_code": "FORECAST_INFERENCE_FAILED",
            "message": f"Price forecasting service encountered an error: {str(e)}"
        }

    output = PriceForecastOutput(
        crop=normalize_crop(validated_input.crop) or validated_input.crop,
        commodity_name=commodity_name,
        category=cat,
        point_estimate_lkr=point_price,
        lower_range_lkr=lo_80,
        upper_range_lkr=hi_80,
        confidence_level=0.80,
        unit=f"LKR/{unit}" if not unit.startswith("LKR") else unit,
        horizon_weeks=h,
        base_date=base_date,
        target_date=target_date,
        model_used=model_used,
        district_note=district_note,
        source=f"Sri Lankan Market Vegetable Price Forecasting Pipeline ({model_used}, Conformal 80%)"
    )

    return output.model_dump()
