"""
Tier A Price Seasonality Analysis (agent/optimizer/seasonality.py)
================================================================
Computes harvest-month retail and farm-gate price seasonality curves for the
9 Tier A commercial vegetable crops, labeled strictly as 'historical_seasonality'
and never presented as an ML forecast.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
import pandas as pd
from pydantic import BaseModel, Field, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
WIDE_PRICES_PATH = WORKSPACE_ROOT / "Price folder" / "veg_price_forecasting" / "data" / "raw" / "vegetables_wide.csv"

from agent.tools.normalizer import normalize_crop, to_price_vegetable
from agent.optimizer.scenarios import TIER_A_CROPS, FARM_SHARE_OF_RETAIL

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December"
}

SPELLING_FIXES = {
    "Bitter Guard": "Bitter Gourd",
    "Cabbagge Seed": "Cabbage Seed",
    "Tomatoe No1.": "Tomato No1."
}


class MonthSeasonality(BaseModel):
    month: int
    month_name: str
    retail_price_mean_lkr_kg: float
    retail_price_std_lkr_kg: float
    farm_share_pct: float
    farm_gate_price_lkr_kg: float
    sample_weeks_count: int
    price_source_type: str = "historical_seasonality"


class CropSeasonalityOutput(BaseModel):
    crop: str
    commodity_name: str
    is_tier_a: bool = True
    farm_share_pct: float
    monthly_seasonality: List[MonthSeasonality]
    peak_retail_month: str
    lowest_retail_month: str
    price_source_type: str = "historical_seasonality"
    source: str = "Central Bank of Sri Lanka Weekly Price Bulletins (2017-2026 Multi-Year Seasonality)"
    label_note: str = "historical_seasonality: Historical multi-year seasonal average (never presented as a forward forecast)"


def get_tier_a_price_seasonality(crop: Optional[str] = None) -> Dict[str, Any]:
    """
    Computes monthly historical retail price and farm-gate adjusted price seasonality
    for the 9 Tier A commercial vegetable crops.

    Parameters:
    - crop: Specific Tier A crop name, or None for all 9 Tier A crops.

    Returns:
    - Dictionary with seasonality curves labeled as 'historical_seasonality'.
    """
    if not WIDE_PRICES_PATH.exists():
        return {"status": "error", "message": f"Price data not found at {WIDE_PRICES_PATH}"}

    df = pd.read_csv(WIDE_PRICES_PATH)
    df = df.rename(columns=SPELLING_FIXES)

    target_crops = [crop] if crop else sorted(list(TIER_A_CROPS))
    results = {}

    for c in target_crops:
        norm_c = normalize_crop(c) or c
        if norm_c not in TIER_A_CROPS:
            results[norm_c] = {
                "status": "error",
                "message": f"Crop '{c}' is not one of the 9 Tier A crops ({sorted(list(TIER_A_CROPS))})."
            }
            continue

        comm_name = to_price_vegetable(norm_c)
        if not comm_name or comm_name not in df.columns:
            results[norm_c] = {
                "status": "error",
                "message": f"Commodity column for '{norm_c}' not found in wide price dataset."
            }
            continue

        farm_share = FARM_SHARE_OF_RETAIL.get(norm_c, 50.0)
        monthly_records: List[MonthSeasonality] = []

        for m in range(1, 13):
            sub = df[df["month"] == m][comm_name].dropna()
            m_mean = float(sub.mean()) if len(sub) > 0 else 0.0
            m_std = float(sub.std()) if len(sub) > 1 else (m_mean * 0.15)
            fg_price = round(m_mean * (farm_share / 100.0), 2)

            monthly_records.append(MonthSeasonality(
                month=m,
                month_name=MONTH_NAMES[m],
                retail_price_mean_lkr_kg=round(m_mean, 2),
                retail_price_std_lkr_kg=round(m_std, 2),
                farm_share_pct=farm_share,
                farm_gate_price_lkr_kg=fg_price,
                sample_weeks_count=len(sub),
                price_source_type="historical_seasonality"
            ))

        # Find peak and trough months
        peak_m = max(monthly_records, key=lambda x: x.retail_price_mean_lkr_kg)
        low_m = min(monthly_records, key=lambda x: x.retail_price_mean_lkr_kg)

        crop_out = CropSeasonalityOutput(
            crop=norm_c,
            commodity_name=comm_name,
            farm_share_pct=farm_share,
            monthly_seasonality=monthly_records,
            peak_retail_month=f"{peak_m.month_name} (Rs {peak_m.retail_price_mean_lkr_kg:.2f}/kg)",
            lowest_retail_month=f"{low_m.month_name} (Rs {low_m.retail_price_mean_lkr_kg:.2f}/kg)"
        )
        results[norm_c] = crop_out.model_dump()

    if crop and len(results) == 1:
        single_res = list(results.values())[0]
        return single_res

    return {
        "status": "success",
        "crops_evaluated": list(results.keys()),
        "seasonality": results,
        "price_source_type": "historical_seasonality",
        "policy": "Labelled as historical seasonality; never presented as a forecast."
    }
