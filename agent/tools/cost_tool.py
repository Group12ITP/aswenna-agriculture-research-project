"""
Cultivation Cost Prediction Tool (agent/tools/cost_tool.py)
===========================================================
Predicts agricultural cultivation expenditure for Sri Lankan smallholders
using the Department of Agriculture / SEPC leak-free ExtraTrees regression model.
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any, List, Union
import pandas as pd
from pydantic import BaseModel, Field, field_validator, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
COC_DIR = WORKSPACE_ROOT / "COC folder"
COC_SCRIPTS_DIR = COC_DIR / "scripts"

for p in [str(COC_DIR), str(COC_SCRIPTS_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from agent.tools.normalizer import normalize_crop, normalize_district, normalize_season, to_cost_crop

# Load empirical model metadata & valid combinations
DATA_PATH = COC_DIR / "data" / "processed" / "coc_model_ready.csv"
if not DATA_PATH.exists():
    DATA_PATH = COC_DIR / "coc_model_ready.csv"

# Pre-load valid (Crop, District) matrix from disk truth
VALID_CROP_DISTRICTS: Dict[str, List[str]] = {}
BREAKDOWN_RATIOS: Dict[str, Dict[str, float]] = {}

if DATA_PATH.exists():
    _df = pd.read_csv(DATA_PATH)
    for c, grp in _df.groupby("Crop"):
        VALID_CROP_DISTRICTS[c] = sorted(grp["District"].dropna().unique().tolist())
    
    # Pre-calculate median component ratios
    for c, grp in _df.groupby("Crop"):
        lab = float((grp["Labour_Cost"] / grp["Total_Cost_Incl_Imputed"]).median())
        mach = float((grp["Machinery_Cost"] / grp["Total_Cost_Incl_Imputed"]).median())
        mat = float((grp["Material_Cost"] / grp["Total_Cost_Incl_Imputed"]).median())
        tot = lab + mach + mat
        if tot <= 0:
            tot = 1.0
            lab, mach, mat = 0.5, 0.3, 0.2
        BREAKDOWN_RATIOS[c] = {
            "labour_pct": round((lab / tot) * 100.0, 1),
            "material_pct": round((mat / tot) * 100.0, 1),
            "machinery_pct": round((mach / tot) * 100.0, 1)
        }

# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class CostPredictionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str = Field(..., description="Target agricultural crop (e.g. 'Tomato', 'Carrot', 'තක්කාලි')")
    district: str = Field(..., description="Agrarian district or project system (e.g. 'Badulla', 'Anuradhapura')")
    season: str = Field(..., description="Cultivation season: 'Maha' or 'Yala'")
    area_acres: float = Field(1.0, gt=0.0, description="Farm size in acres (must be > 0)")
    irrigation_type: Optional[str] = Field(None, description="Water regime ('Irrigated', 'Rainfed'). If omitted, defaults to the empirical regime for the district.")
    reference_year: Optional[int] = Field(2025, ge=2014, le=2030, description="Baseline projection year (defaults to latest training anchor: 2025)")
    usd_lkr_rate: Optional[float] = Field(300.73, ge=50.0, le=1000.0, description="USD/LKR exchange rate (defaults to 2025 anchor: 300.73)")


class CostComponents(BaseModel):
    labour_lkr: float
    material_lkr: float
    machinery_lkr: float
    labour_pct: float
    material_pct: float
    machinery_pct: float


class CostPredictionOutput(BaseModel):
    status: str = "success"
    crop: str
    district: str
    season: str
    irrigation_type: str
    area_acres: float
    cost_per_acre_lkr: float
    total_cost_lkr: float
    lower_range_lkr: float
    upper_range_lkr: float
    confidence_level: float = 0.80
    units: Dict[str, str] = {
        "total_cost": "LKR",
        "cost_per_acre": "LKR/acre",
        "area": "acres"
    }
    cost_components: CostComponents
    top_drivers: List[Dict[str, Any]]
    source: str = "DOA Socio Economics and Planning Centre (SEPC) Cost of Cultivation Model (ExtraTreesRegressor v2, 2014-2025)"


# =============================================================================
# TOOL FUNCTION
# =============================================================================

def predict_cost(
    crop: str,
    district: str,
    season: str,
    area_acres: float = 1.0,
    irrigation_type: Optional[str] = None,
    reference_year: int = 2025,
    usd_lkr_rate: float = 300.73
) -> Dict[str, Any]:
    """
    Predicts agricultural cultivation cost for a specific crop, district, and season in Sri Lanka.

    Returns structured point estimate and 80% prediction interval in LKR.
    Returns clear error object if input is out of range or has no empirical data.
    """
    # 1. Pydantic validation
    try:
        validated_input = CostPredictionInput(
            crop=crop,
            district=district,
            season=season,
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

    # 2. Name normalization
    canonical_crop = to_cost_crop(validated_input.crop)
    if not canonical_crop:
        norm_crop = normalize_crop(validated_input.crop)
        return {
            "status": "error",
            "error_code": "UNSUPPORTED_CROP",
            "message": f"Crop '{crop}' is not supported by the Cost of Cultivation model. Supported crops ({len(VALID_CROP_DISTRICTS)}): {sorted(list(VALID_CROP_DISTRICTS.keys()))}.",
            "details": {"requested_crop": crop, "normalized_crop": norm_crop}
        }

    canonical_district = normalize_district(validated_input.district)
    if not canonical_district:
        return {
            "status": "error",
            "error_code": "UNKNOWN_DISTRICT",
            "message": f"District '{district}' was not recognized as a valid Sri Lankan district or agrarian project area.",
            "details": {"requested_district": district}
        }

    canonical_season = normalize_season(validated_input.season)
    if not canonical_season:
        return {
            "status": "error",
            "error_code": "INVALID_SEASON",
            "message": f"Season '{season}' is invalid. Allowed values: 'Maha' or 'Yala'.",
            "details": {"requested_season": season}
        }

    # 3. Guard against unsupported (Crop, District) combinations
    valid_districts = VALID_CROP_DISTRICTS.get(canonical_crop, [])
    if canonical_district not in valid_districts:
        return {
            "status": "error",
            "error_code": "UNSUPPORTED_COMBINATION",
            "message": (
                f"Crop '{canonical_crop}' has no empirical field survey data for district '{canonical_district}' "
                f"in Department of Agriculture records. Valid historical districts for {canonical_crop}: {valid_districts}."
            ),
            "details": {
                "crop": canonical_crop,
                "requested_district": canonical_district,
                "supported_districts": valid_districts
            }
        }

    # 4. Resolve irrigation type
    eff_irrigation = validated_input.irrigation_type
    if not eff_irrigation:
        # Default based on historical predominance for this combination
        if canonical_crop == "Paddy" and canonical_district in ["Kurunegala", "Kalutara", "Gampaha"]:
            eff_irrigation = "Rainfed"
        else:
            eff_irrigation = "Irrigated"
    else:
        norm_irr = eff_irrigation.strip().capitalize()
        if norm_irr not in ["Irrigated", "Rainfed", "Unspecified"]:
            return {
                "status": "error",
                "error_code": "INVALID_IRRIGATION_TYPE",
                "message": f"Irrigation type '{eff_irrigation}' is invalid. Allowed: 'Irrigated', 'Rainfed', 'Unspecified'."
            }
        eff_irrigation = norm_irr

    # 5. Call Model Inference
    try:
        from predict_with_intervals import predict_with_interval
        
        feature_row = {
            "District": canonical_district,
            "Crop": canonical_crop,
            "Season": canonical_season,
            "Irrigation_Type": eff_irrigation,
            "Year_Start": validated_input.reference_year,
            "USD_LKR_Rate": validated_input.usd_lkr_rate,
            "Prev_Season_Total_Cost_Incl_Imputed": None
        }

        pred_obj = predict_with_interval(feature_row, confidence=0.80)
        cost_per_acre = float(pred_obj.predicted_cost)
        low_per_acre = float(pred_obj.interval_low)
        high_per_acre = float(pred_obj.interval_high)
        top_drivers = pred_obj.top_drivers
        model_version = getattr(pred_obj, "model_version", "extratrees_champion_v2")
    except Exception as e:
        return {
            "status": "error",
            "error_code": "INFERENCE_FAILED",
            "message": f"Underlying cost model failed during inference: {str(e)}"
        }

    # 6. Scale by area
    area = validated_input.area_acres
    total_cost = round(cost_per_acre * area, 2)
    total_low = round(low_per_acre * area, 2)
    total_high = round(high_per_acre * area, 2)

    # 7. Sub-components breakdown
    ratios = BREAKDOWN_RATIOS.get(canonical_crop, {"labour_pct": 55.0, "material_pct": 30.0, "machinery_pct": 15.0})
    lab_lkr = round(total_cost * (ratios["labour_pct"] / 100.0), 2)
    mat_lkr = round(total_cost * (ratios["material_pct"] / 100.0), 2)
    mach_lkr = round(total_cost - lab_lkr - mat_lkr, 2)

    output = CostPredictionOutput(
        crop=canonical_crop,
        district=canonical_district,
        season=canonical_season,
        irrigation_type=eff_irrigation,
        area_acres=area,
        cost_per_acre_lkr=round(cost_per_acre, 2),
        total_cost_lkr=total_cost,
        lower_range_lkr=total_low,
        upper_range_lkr=total_high,
        confidence_level=0.80,
        cost_components=CostComponents(
            labour_lkr=lab_lkr,
            material_lkr=mat_lkr,
            machinery_lkr=mach_lkr,
            labour_pct=ratios["labour_pct"],
            material_pct=ratios["material_pct"],
            machinery_pct=ratios["machinery_pct"]
        ),
        top_drivers=top_drivers,
        source=f"DOA Socio Economics and Planning Centre (SEPC) Cost of Cultivation Model ({model_version}, 2014-2025)"
    )

    return output.model_dump()
