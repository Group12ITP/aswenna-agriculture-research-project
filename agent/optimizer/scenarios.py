"""
Scenario Enumeration and History Validation (agent/optimizer/scenarios.py)
========================================================================
Enumerates valid agricultural scenarios (crop x season x irrigation) based strictly
on observed field survey history in Department of Agriculture records (coc_model_ready.csv).
Treats 'Unspecified' irrigation as its own category and never presents it as a lever.
Compares Irrigated vs Rainfed only where both were observed for the same crop/district/season.
Attaches harvest windows and variety maturity data ONLY for Green Chilli; all other
crops return 'NO_CALENDAR: planting timing not supported'.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
COC_DATA_PATH = WORKSPACE_ROOT / "COC folder" / "data" / "processed" / "coc_model_ready.csv"
JOINED_COST_PRICE_PATH = WORKSPACE_ROOT / "profit_engine" / "joined_cost_price.csv"

from agent.tools.normalizer import (
    normalize_crop,
    normalize_district,
    normalize_season,
    to_cost_crop,
    to_calendar_crop,
    DISTRICT_CATALOG,
)
from agent.optimizer.config import (
    FALLBACK_MIN_SAMPLE_SIZE,
    TIER_B_MIN_RECENCY_YEAR,
    TIER_B_MIN_RECENT_COUNT,
    LOW_SAMPLE_THRESHOLD,
    LOW_SAMPLE_FARM_SHARE_THRESHOLD,
    LATEST_PRICE_STALE_THRESHOLD_YEAR,
    COST_REFERENCE_STALE_THRESHOLD_YEAR,
    REFERENCE_MARGIN_MIN_SAMPLE_SIZE,
)

# 9 Tier A commercial vegetable crops with active ML forecasting models
TIER_A_CROPS = {
    "Bitter Gourd", "Brinjal", "Cabbage", "Capsicum", "Carrot",
    "Green Chilli", "Pole Bean", "Pumpkin", "Tomato"
}

# Empirical farm-share ratios from profit_engine/joined_cost_price.csv
FARM_SHARE_OF_RETAIL: Dict[str, float] = {
    "Bitter Gourd": 61.35,
    "Pole Bean": 51.73,
    "Capsicum": 50.29,
    "Carrot": 48.84,
    "Brinjal": 48.57,
    "Green Chilli": 41.90,
    "Tomato": 41.65,
    "Pumpkin": 26.60,
    "Cabbage": 26.42,
    "Beetroot": 72.12,
}

# Number of rows per crop in joined_cost_price.csv
TIER_A_SAMPLE_COUNTS: Dict[str, int] = {
    "Bitter Gourd": 4,
    "Brinjal": 12,
    "Cabbage": 11,
    "Capsicum": 5,
    "Carrot": 13,
    "Green Chilli": 12,
    "Pole Bean": 17,
    "Pumpkin": 5,
    "Tomato": 19,
}

# Green Chilli maturity and calendar specifications
GREEN_CHILLI_MATURITY = {
    "varieties": [
        {"name": "M.I 2", "pod_type": "green/dry", "spacing": "60 cm x 45 cm", "standard_yield_kg_ac": 1600.0},
        {"name": "K.A 2", "pod_type": "green/dry", "spacing": "60 cm x 45 cm", "standard_yield_kg_ac": 1600.0},
        {"name": "M.I. Green", "pod_type": "fresh green", "spacing": "60 cm x 60 cm", "standard_yield_kg_ac": 1600.0},
        {"name": "Galkiriyagama Selection", "pod_type": "fresh green", "spacing": "60 cm x 60 cm", "standard_yield_kg_ac": 1600.0},
        {"name": "I Veraniya 01", "pod_type": "long green", "spacing": "60 cm x 60 cm", "standard_yield_kg_ac": 1600.0},
        {"name": "M.I.C.H -3", "pod_type": "green/dry hybrid", "spacing": "60 cm x 60 cm", "standard_yield_kg_ac": 1600.0}
    ],
    "green_pod_maturity_weeks": "8 - 10 weeks after transplanting",
    "dry_pod_maturity_weeks": "14 - 16 weeks after transplanting",
    "harvest_frequency": "Every 7 to 10 days (8 to 12 pickings)"
}


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str
    district: str
    season: str
    irrigation_type: str
    yield_kg_ac: Optional[float] = None
    yield_sample_count: int = 0
    yield_status: str = "observed"  # "observed" or "no_observed_yield"
    yield_samples: List[float] = []
    low_sample_yield: bool = False
    harvest_window: Optional[str] = None
    target_harvest_month: Optional[int] = None
    harvest_window_status: str
    maturity_data: Optional[Dict[str, Any]] = None
    is_tier_a: bool
    farm_share_pct: Optional[float] = None
    farm_share_sample_count: Optional[int] = None
    low_sample_farm_share: bool = False
    cash_to_economic_ratio: float = 1.0
    tier_b_farm_gate_median: Optional[float] = None
    tier_b_sample_count: int = 0
    tier_b_survey_years_count: int = 0
    tier_b_fewer_than_3_years: bool = False
    price_years_used: List[int] = []
    price_year_stale: bool = False
    recent_survey_rows_ge_2023_count: int = 0
    yield_price_fallback_to_crop_district: bool = False
    paired_survey_rows: List[Dict[str, Any]] = []
    break_even_price_lkr_kg: Optional[float] = None
    latest_observed_farm_gate_price: Optional[float] = None
    latest_observed_price_year: Optional[int] = None
    latest_price_year_stale: bool = False
    cost_reference_cost_lkr: Optional[float] = None
    cost_reference_year: Optional[int] = None
    cost_reference_year_stale: bool = False
    reference_margin_latest_lkr: Optional[float] = None
    reference_margin_year: Optional[int] = None
    reference_margin_n: int = 0
    reference_margin_note: Optional[str] = None
    reference_margin_explanation: Optional[str] = None
    reference_margin_stale: bool = False
    reference_margin_low_sample: bool = False
    irrigation_lever_status: str
    irrigation_counterpart_available: bool = False
    notes: Optional[str] = None


class SkippedScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str
    district: str
    season: str
    irrigation_type: str
    reason: str


# =============================================================================
# EMPIRICAL DATA REPOSITORY
# =============================================================================

class ScenarioRepository:
    """Caches observed combinations, empirical yields, cash ratios, and Tier B survey prices."""

    def __init__(self):
        self._df: Optional[pd.DataFrame] = None
        self._joined_df: Optional[pd.DataFrame] = None
        self._combos: Optional[pd.DataFrame] = None
        self._yield_map: Dict[Tuple[str, str, str, str], Dict[str, Any]] = {}
        self._yield_grp_map: Dict[Tuple[str, str, str], List[float]] = {}
        self._cash_ratios: Dict[str, float] = {}
        self._tier_b_prices: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._farm_share_rows: Dict[str, List[float]] = {}
        self._paired_grp_rows: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
        self._paired_dist_rows: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        self._dual_irrigation_combos: set = set()
        self._latest_survey_cost_map: Dict[Tuple[str, str, str, str], Dict[str, Any]] = {}
        self._reference_margin_map: Dict[Tuple[str, str, str, str], Dict[str, Any]] = {}
        self._load_data()

    def _load_data(self):
        if not COC_DATA_PATH.exists():
            return
        self._df = pd.read_csv(COC_DATA_PATH)

        # Standardize strings
        self._df["Crop"] = self._df["Crop"].astype(str).str.strip()
        self._df["District"] = self._df["District"].astype(str).str.strip()
        self._df["Season"] = self._df["Season"].astype(str).str.strip()
        self._df["Irrigation_Type"] = self._df["Irrigation_Type"].astype(str).str.strip()

        # Build unique observed combos
        self._combos = self._df[["Crop", "District", "Season", "Irrigation_Type"]].drop_duplicates().sort_values(
            by=["Crop", "District", "Season", "Irrigation_Type"]
        ).reset_index(drop=True)

        # 1. Dual Irrigation combos (Irrigated AND Rainfed observed for same crop/district/season)
        for (c, d, s), grp in self._df.groupby(["Crop", "District", "Season"]):
            irrs = set(grp["Irrigation_Type"].unique())
            if "Irrigated" in irrs and "Rainfed" in irrs:
                self._dual_irrigation_combos.add((c, d, s))

        # 2. Cash-to-Economic Ratios per crop: median(Total_Cost_Excl_Imputed / Total_Cost_Incl_Imputed)
        self._df["cash_ratio_temp"] = self._df["Total_Cost_Excl_Imputed"] / self._df["Total_Cost_Incl_Imputed"]
        for c, grp in self._df.groupby("Crop"):
            med_ratio = grp["cash_ratio_temp"].dropna().median()
            self._cash_ratios[c] = round(float(med_ratio), 4) if pd.notna(med_ratio) else 0.70

        # 3. Group yields per (Crop, District, Season) for empirical Monte Carlo sampling
        for (c, d, s), grp in self._df.groupby(["Crop", "District", "Season"]):
            valid_y = grp[grp["Average_Yield_kg_ac"] > 0]["Average_Yield_kg_ac"].dropna().tolist()
            self._yield_grp_map[(c, d, s)] = [float(y) for y in valid_y]

        # 4. Detailed yield info per (Crop, District, Season, Irrigation_Type)
        for (c, d, s, irr), grp in self._df.groupby(["Crop", "District", "Season", "Irrigation_Type"]):
            valid_yields = grp[grp["Average_Yield_kg_ac"] > 0]["Average_Yield_kg_ac"].dropna().tolist()
            if len(valid_yields) > 0:
                self._yield_map[(c, d, s, irr)] = {
                    "yield_kg_ac": float(round(np.median(valid_yields), 1)),
                    "min_yield": float(round(min(valid_yields), 1)),
                    "max_yield": float(round(max(valid_yields), 1)),
                    "sample_count": int(len(valid_yields)),
                    "samples": [float(y) for y in valid_yields],
                    "status": "observed"
                }
            else:
                self._yield_map[(c, d, s, irr)] = {
                    "yield_kg_ac": None,
                    "min_yield": None,
                    "max_yield": None,
                    "sample_count": 0,
                    "samples": [],
                    "status": "no_observed_yield"
                }

        # 5. Tier B Prices: median Price_of_Produce from most recent 3 survey years per (Crop, District)
        for (c, d), grp in self._df.groupby(["Crop", "District"]):
            valid_p = grp[grp["Price_of_Produce"] > 0]
            if len(valid_p) > 0:
                years = sorted(valid_p["Year_Start"].dropna().unique().tolist())
                recent_3_years = years[-3:] if len(years) >= 3 else years
                recent_rows = valid_p[valid_p["Year_Start"].isin(recent_3_years)]["Price_of_Produce"].dropna().tolist()
                med_p = float(round(np.median(recent_rows), 2)) if len(recent_rows) > 0 else None
                self._tier_b_prices[(c, d)] = {
                    "median_price": med_p,
                    "recent_years": [int(y) for y in recent_3_years],
                    "total_years_observed": len(years),
                    "sample_count": len(recent_rows),
                    "fewer_than_3_years": (len(years) < 3),
                    "samples": [float(p) for p in recent_rows]
                }

        # 6. Paired survey rows (yield and Price_of_Produce paired for empirical joint bootstrapping)
        valid_paired = self._df[(self._df["Average_Yield_kg_ac"] > 0) & (self._df["Price_of_Produce"] > 0)]
        for (c, d, s), grp in valid_paired.groupby(["Crop", "District", "Season"]):
            rows = []
            for _, r in grp.iterrows():
                rows.append({
                    "yield_kg_ac": float(r["Average_Yield_kg_ac"]),
                    "price_of_produce": float(r["Price_of_Produce"]),
                    "year": int(r["Year_Start"]),
                    "season": str(r["Season"])
                })
            self._paired_grp_rows[(c, d, s)] = rows

        for (c, d), grp in valid_paired.groupby(["Crop", "District"]):
            rows = []
            for _, r in grp.iterrows():
                rows.append({
                    "yield_kg_ac": float(r["Average_Yield_kg_ac"]),
                    "price_of_produce": float(r["Price_of_Produce"]),
                    "year": int(r["Year_Start"]),
                    "season": str(r["Season"])
                })
            self._paired_dist_rows[(c, d)] = rows

        # 7. Farm Share per-row distribution from joined_cost_price.csv
        if JOINED_COST_PRICE_PATH.exists():
            self._joined_df = pd.read_csv(JOINED_COST_PRICE_PATH)
            for c, grp in self._joined_df.groupby("Crop"):
                ratios = grp["farm_share_of_retail_pct"].dropna().tolist()
                self._farm_share_rows[c] = [float(r) for r in ratios]

        # 8. Latest survey cost per (Crop, District, Season, Irrigation_Type)
        for (c, d, s, irr), grp in self._df.groupby(["Crop", "District", "Season", "Irrigation_Type"]):
            valid_c = grp[grp["Total_Cost_Incl_Imputed"] > 0]
            if not valid_c.empty:
                latest_r = valid_c.sort_values("Year_Start", ascending=False).iloc[0]
                self._latest_survey_cost_map[(c, d, s, irr)] = {
                    "cost_lkr": float(latest_r["Total_Cost_Incl_Imputed"]),
                    "year": int(latest_r["Year_Start"])
                }

        # 9. Latest survey realized margin per (Crop, District, Season, Irrigation_Type)
        for (c, d, s, irr), grp in self._df.groupby(["Crop", "District", "Season", "Irrigation_Type"]):
            valid_m = grp[(grp["Average_Yield_kg_ac"] > 0) & (grp["Price_of_Produce"] > 0) & (grp["Total_Cost_Incl_Imputed"] > 0)]
            if not valid_m.empty:
                latest_yr = int(valid_m["Year_Start"].max())
                latest_rows = valid_m[valid_m["Year_Start"] == latest_yr]
                margins = (latest_rows["Average_Yield_kg_ac"] * latest_rows["Price_of_Produce"] - latest_rows["Total_Cost_Incl_Imputed"]).dropna().tolist()
                if len(margins) > 0:
                    med_margin = float(round(np.median(margins), 2))
                    self._reference_margin_map[(c, d, s, irr)] = {
                        "year": latest_yr,
                        "n": len(valid_m),
                        "median_margin_lkr": med_margin,
                        "margins": margins
                    }

    @property
    def observed_combinations(self) -> pd.DataFrame:
        if self._combos is None:
            self._load_data()
        return self._combos

    def get_cash_ratio(self, crop: str) -> float:
        return self._cash_ratios.get(crop, 0.70)

    def has_dual_irrigation(self, crop: str, district: str, season: str) -> bool:
        return (crop, district, season) in self._dual_irrigation_combos

    def get_yield_info(self, crop: str, district: str, season: str, irrigation: str) -> Dict[str, Any]:
        key = (crop, district, season, irrigation)
        if key in self._yield_map:
            return self._yield_map[key]
        return {
            "yield_kg_ac": None,
            "min_yield": None,
            "max_yield": None,
            "sample_count": 0,
            "samples": [],
            "status": "unobserved_combo"
        }

    def get_yield_group_samples(self, crop: str, district: str, season: str) -> List[float]:
        return self._yield_grp_map.get((crop, district, season), [])

    def get_tier_b_price_info(self, crop: str, district: str) -> Dict[str, Any]:
        return self._tier_b_prices.get((crop, district), {
            "median_price": None,
            "recent_years": [],
            "total_years_observed": 0,
            "sample_count": 0,
            "fewer_than_3_years": True,
            "samples": []
        })

    def get_paired_survey_rows(self, crop: str, district: str, season: str) -> Dict[str, Any]:
        """
        Returns paired survey rows (yield and Price_of_Produce) within the same crop/district/season group.
        Falls back to crop/district pooling across seasons if N < FALLBACK_MIN_SAMPLE_SIZE (5),
        setting yield_price_fallback_to_crop_district = True.
        """
        grp_rows = self._paired_grp_rows.get((crop, district, season), [])
        if len(grp_rows) >= FALLBACK_MIN_SAMPLE_SIZE:
            rows = grp_rows
            is_fallback = False
        else:
            dist_rows = self._paired_dist_rows.get((crop, district), [])
            if len(dist_rows) > 0:
                rows = dist_rows
                is_fallback = (len(grp_rows) < FALLBACK_MIN_SAMPLE_SIZE)
            else:
                rows = grp_rows
                is_fallback = False

        years = sorted(list(set(int(r["year"]) for r in rows))) if rows else []
        prices = [float(r["price_of_produce"]) for r in rows]
        yields = [float(r["yield_kg_ac"]) for r in rows]
        med_price = float(round(np.median(prices), 2)) if prices else None
        med_yield = float(round(np.median(yields), 1)) if yields else None
        recent_count = sum(1 for r in rows if int(r["year"]) >= TIER_B_MIN_RECENCY_YEAR)
        is_stale = (len(years) > 0 and recent_count < TIER_B_MIN_RECENT_COUNT)

        return {
            "rows": rows,
            "sample_count": len(rows),
            "price_years_used": years,
            "recent_survey_rows_ge_2023_count": recent_count,
            "price_year_stale": is_stale,
            "yield_price_fallback_to_crop_district": is_fallback,
            "median_price": med_price,
            "median_yield": med_yield,
            "fewer_than_3_years": (len(years) < 3)
        }

    def get_latest_survey_price(self, crop: str, district: str, season: Optional[str] = None) -> Dict[str, Any]:
        """Returns the most recent survey observation of Price_of_Produce and its year."""
        if self._df is None or self._df.empty:
            return {"price": None, "year": None}
        sub = self._df[(self._df["Crop"] == crop) & (self._df["District"] == district) & (self._df["Price_of_Produce"] > 0)]
        if season:
            sub_s = sub[sub["Season"] == season]
            if not sub_s.empty:
                sub = sub_s
        if sub.empty:
            sub = self._df[(self._df["Crop"] == crop) & (self._df["Price_of_Produce"] > 0)]
        if sub.empty:
            return {"price": None, "year": None}
        latest_r = sub.sort_values("Year_Start", ascending=False).iloc[0]
        return {
            "price": float(latest_r["Price_of_Produce"]),
            "year": int(latest_r["Year_Start"])
        }

    def get_latest_survey_cost(self, crop: str, district: str, season: Optional[str] = None, irrigation: Optional[str] = None) -> Dict[str, Any]:
        """Returns the most recent survey observation of Total_Cost_Incl_Imputed and its Year_Start."""
        if season and irrigation and (crop, district, season, irrigation) in self._latest_survey_cost_map:
            return self._latest_survey_cost_map[(crop, district, season, irrigation)]
        if self._df is None or self._df.empty:
            return {"cost_lkr": None, "year": None}
        sub = self._df[(self._df["Crop"] == crop) & (self._df["District"] == district) & (self._df["Total_Cost_Incl_Imputed"] > 0)]
        if season:
            sub_s = sub[sub["Season"] == season]
            if not sub_s.empty:
                sub = sub_s
        if irrigation:
            sub_i = sub[sub["Irrigation_Type"] == irrigation]
            if not sub_i.empty:
                sub = sub_i
        if sub.empty:
            return {"cost_lkr": None, "year": None}
        latest_r = sub.sort_values("Year_Start", ascending=False).iloc[0]
        return {
            "cost_lkr": float(latest_r["Total_Cost_Incl_Imputed"]),
            "year": int(latest_r["Year_Start"])
        }

    def get_yield_district_samples(self, crop: str, district: str) -> List[float]:
        dist_rows = self._paired_dist_rows.get((crop, district), [])
        if dist_rows:
            return [float(r["yield_kg_ac"]) for r in dist_rows]
        return []

    def get_farm_share_rows(self, crop: str) -> List[float]:
        return self._farm_share_rows.get(crop, [])

    def get_reference_margin(self, crop: str, district: str, season: str, irrigation: str) -> Dict[str, Any]:
        """
        Returns the median realized margin of survey rows of the same crop/district/season/irrigation
        in the latest survey year available for that group, with year, sample count N, and stale flags.
        """
        key = (crop, district, season, irrigation)
        if key in self._reference_margin_map:
            info = self._reference_margin_map[key]
            year = info["year"]
            n = info["n"]
            med_margin = info["median_margin_lkr"]
            is_stale = (year < LATEST_PRICE_STALE_THRESHOLD_YEAR)
            is_low_sample = (n < REFERENCE_MARGIN_MIN_SAMPLE_SIZE)
            if is_stale:
                return {
                    "reference_margin_latest_lkr": None,
                    "reference_margin_year": year,
                    "reference_margin_n": n,
                    "reference_margin_stale": True,
                    "reference_margin_low_sample": is_low_sample,
                    "reference_margin_explanation": f"Latest survey margin is from {year} and is too old to compare.",
                    "reference_margin_note": f"Latest survey margin is from {year} (N={n}) and is too old to display (before 2023)."
                }
            else:
                return {
                    "reference_margin_latest_lkr": med_margin,
                    "reference_margin_year": year,
                    "reference_margin_n": n,
                    "reference_margin_stale": False,
                    "reference_margin_low_sample": is_low_sample,
                    "reference_margin_explanation": f"In {year}, {n} surveyed farms in this group earned a median of Rs {med_margin:,.2f} per acre.",
                    "reference_margin_note": f"In {year}, {n} surveyed farms in this group earned a median of Rs {med_margin:,.2f} per acre after counting family labour and own land at estimated value (economic cost). This is what happened, not a forecast."
                }
        return {
            "reference_margin_latest_lkr": None,
            "reference_margin_year": None,
            "reference_margin_n": 0,
            "reference_margin_stale": True,
            "reference_margin_low_sample": True,
            "reference_margin_explanation": "No historical survey records with complete yield, price, and cost available for this group.",
            "reference_margin_note": "No historical survey records available for this group."
        }


_REPO = ScenarioRepository()


# =============================================================================
# HARVEST WINDOW & CALENDAR RESOLUTION
# =============================================================================

def resolve_harvest_window(
    crop: str,
    district: str,
    season: str
) -> Tuple[Optional[str], Optional[int], str, Optional[Dict[str, Any]]]:
    """
    Returns planting/harvest window and variety maturity data ONLY for Green Chilli.
    For all other crops, strictly returns 'NO_CALENDAR: planting timing not supported'.
    """
    canonical_crop = to_cost_crop(crop) or normalize_crop(crop)
    canonical_season = normalize_season(season)

    if canonical_crop == "Green Chilli":
        if canonical_season == "Maha":
            return (
                "December W3 - January W4",
                1,  # Target harvest month: January (Month 1)
                "calendar_and_price_matched: DOA Chilli calendar window (Maha: Planting Oct W3-Nov W1, Harvest Dec W3-Jan W4).",
                GREEN_CHILLI_MATURITY
            )
        elif canonical_season == "Yala":
            return (
                "May W4 - June W4",
                6,  # Target harvest month: June (Month 6)
                "calendar_and_price_matched: DOA Chilli calendar window (Yala: Planting Apr W1-Apr W3, Harvest May W4-Jun W4).",
                GREEN_CHILLI_MATURITY
            )

    return (
        None,
        None,
        "NO_CALENDAR: planting timing not supported",
        None
    )


# =============================================================================
# SCENARIO ENUMERATION & FILTERING
# =============================================================================

def enumerate_scenarios(
    district: Optional[str] = None,
    season: Optional[str] = None,
    crops: Optional[List[str]] = None,
    irrigation_type: Optional[str] = None
) -> Tuple[List[Scenario], List[SkippedScenario], Dict[str, Any]]:
    """
    Enumerates valid agricultural scenarios strictly from coc_model_ready.csv.
    Enforces candidate crop set for target district, records skipped combinations,
    treats 'Unspecified' irrigation as its own category (never as a lever), and
    flags dual irrigation where both Irrigated and Rainfed were observed.
    """
    combos_df = _REPO.observed_combinations
    if combos_df is None or len(combos_df) == 0:
        return [], [], {}

    # Normalize filters
    norm_dist = normalize_district(district) if district else None
    norm_season = normalize_season(season) if season else None
    norm_irr = irrigation_type.strip().capitalize() if irrigation_type else None
    norm_crops = [to_cost_crop(c) or normalize_crop(c) for c in crops] if crops else None

    # Determine candidate crops for the requested district
    if norm_dist:
        observed_district_crops = sorted(combos_df[combos_df["District"] == norm_dist]["Crop"].unique().tolist())
    else:
        observed_district_crops = sorted(combos_df["Crop"].unique().tolist())

    candidate_metadata = {
        "candidate_crops": observed_district_crops,
        "district": norm_dist or "islandwide",
        "suitability_disclaimer": (
            f"Default candidate crop set consists of crops observed in field surveys for district '{norm_dist or 'islandwide'}'. "
            f"Note: 'Not observed' in Department of Agriculture historical surveys does not necessarily mean "
            f"agronomically 'unsuitable', but reflects survey coverage limitations."
        )
    }

    valid_scenarios: List[Scenario] = []
    skipped_scenarios: List[SkippedScenario] = []

    # Early rejection for unrecognized district or season
    if district and not norm_dist:
        skipped_scenarios.append(SkippedScenario(
            crop="all",
            district=district,
            season=season or "all",
            irrigation_type=irrigation_type or "all",
            reason=f"District '{district}' is not recognized as a valid Sri Lankan district or agrarian project area."
        ))
        return [], skipped_scenarios, candidate_metadata

    if season and not norm_season:
        skipped_scenarios.append(SkippedScenario(
            crop="all",
            district=norm_dist or "all",
            season=season,
            irrigation_type=irrigation_type or "all",
            reason=f"Season '{season}' is invalid. Permitted values: 'Maha' or 'Yala'."
        ))
        return [], skipped_scenarios, candidate_metadata

    # Check for requested crops unobserved in the cost model
    if crops and norm_crops:
        for orig_c, nc in zip(crops, norm_crops):
            if not nc or nc not in combos_df["Crop"].unique():
                skipped_scenarios.append(SkippedScenario(
                    crop=orig_c,
                    district=norm_dist or "all",
                    season=norm_season or "all",
                    irrigation_type=norm_irr or "all",
                    reason=f"Crop '{orig_c}' is not supported by the Cost of Cultivation model."
                ))

    # Iterate over observed combos
    for _, row in combos_df.iterrows():
        c = row["Crop"]
        d = row["District"]
        s = row["Season"]
        i = row["Irrigation_Type"]

        # Apply filters
        if norm_dist and d != norm_dist:
            continue
        if norm_season and s != norm_season:
            continue
        if norm_irr and i != norm_irr:
            continue
        if norm_crops and c not in norm_crops:
            continue

        yield_info = _REPO.get_yield_info(c, d, s, i)
        yield_samples = _REPO.get_yield_group_samples(c, d, s)
        h_win, h_month, h_status, maturity = resolve_harvest_window(c, d, s)
        is_tier_a = (c in TIER_A_CROPS)
        f_share = FARM_SHARE_OF_RETAIL.get(c)
        f_share_n = TIER_A_SAMPLE_COUNTS.get(c)
        cash_ratio = _REPO.get_cash_ratio(c)

        paired_info = _REPO.get_paired_survey_rows(c, d, s)

        if not is_tier_a:
            tier_b_price = paired_info["median_price"]
            tier_b_sample_count = paired_info["sample_count"]
            tier_b_years = len(paired_info["price_years_used"])
            fewer_than_3_yrs = paired_info["fewer_than_3_years"]
            price_years_used = paired_info["price_years_used"]
            price_year_stale = paired_info["price_year_stale"]
            yield_price_fallback = paired_info["yield_price_fallback_to_crop_district"]
            paired_rows = paired_info["rows"]
            if yield_price_fallback and len(yield_samples) < FALLBACK_MIN_SAMPLE_SIZE and len(paired_rows) > 0:
                yield_samples = [float(r["yield_kg_ac"]) for r in paired_rows]
        else:
            tier_b_price = None
            tier_b_sample_count = 0
            tier_b_years = 0
            fewer_than_3_yrs = False
            price_years_used = []
            price_year_stale = False
            if len(yield_samples) < FALLBACK_MIN_SAMPLE_SIZE:
                dist_yields = _REPO.get_yield_district_samples(c, d)
                if len(dist_yields) > len(yield_samples):
                    yield_samples = dist_yields
                    yield_price_fallback = True
                else:
                    yield_price_fallback = False
            else:
                yield_price_fallback = False
            paired_rows = []

        # Irrigation Lever Analysis
        has_dual = _REPO.has_dual_irrigation(c, d, s)
        if i == "Unspecified":
            irr_lever = "NONE: 'Unspecified' irrigation is an observational survey category, not a farmer-controllable management lever."
            irr_counterpart = False
        elif has_dual:
            irr_lever = f"AVAILABLE: Both Irrigated and Rainfed regimes were observed for {c} in {d} ({s})."
            irr_counterpart = True
        else:
            irr_lever = f"NOT_AVAILABLE: Only a single irrigation regime ('{i}') was observed for {c} in {d} ({s}) in Department of Agriculture records."
            irr_counterpart = False

        scenario = Scenario(
            crop=c,
            district=d,
            season=s,
            irrigation_type=i,
            yield_kg_ac=yield_info["yield_kg_ac"],
            yield_sample_count=yield_info["sample_count"],
            yield_status=yield_info["status"],
            yield_samples=yield_samples,
            low_sample_yield=(len(yield_samples) < LOW_SAMPLE_THRESHOLD),
            harvest_window=h_win,
            target_harvest_month=h_month,
            harvest_window_status=h_status,
            maturity_data=maturity,
            is_tier_a=is_tier_a,
            farm_share_pct=f_share,
            farm_share_sample_count=f_share_n,
            low_sample_farm_share=(f_share_n is not None and f_share_n < LOW_SAMPLE_FARM_SHARE_THRESHOLD),
            cash_to_economic_ratio=cash_ratio,
            tier_b_farm_gate_median=tier_b_price,
            tier_b_sample_count=tier_b_sample_count,
            tier_b_survey_years_count=tier_b_years,
            tier_b_fewer_than_3_years=fewer_than_3_yrs,
            price_years_used=price_years_used,
            price_year_stale=price_year_stale,
            recent_survey_rows_ge_2023_count=paired_info.get("recent_survey_rows_ge_2023_count", 0) if not is_tier_a else 0,
            yield_price_fallback_to_crop_district=yield_price_fallback,
            paired_survey_rows=paired_rows,
            break_even_price_lkr_kg=None,  # Computed when cost is predicted
            latest_observed_farm_gate_price=_REPO.get_latest_survey_price(c, d, s)["price"],
            latest_observed_price_year=_REPO.get_latest_survey_price(c, d, s)["year"],
            latest_price_year_stale=bool(_REPO.get_latest_survey_price(c, d, s)["year"] is None or _REPO.get_latest_survey_price(c, d, s)["year"] < LATEST_PRICE_STALE_THRESHOLD_YEAR),
            cost_reference_cost_lkr=_REPO.get_latest_survey_cost(c, d, s, i)["cost_lkr"],
            cost_reference_year=_REPO.get_latest_survey_cost(c, d, s, i)["year"],
            cost_reference_year_stale=bool(_REPO.get_latest_survey_cost(c, d, s, i)["year"] is None or _REPO.get_latest_survey_cost(c, d, s, i)["year"] < COST_REFERENCE_STALE_THRESHOLD_YEAR),
            reference_margin_latest_lkr=_REPO.get_reference_margin(c, d, s, i)["reference_margin_latest_lkr"],
            reference_margin_year=_REPO.get_reference_margin(c, d, s, i)["reference_margin_year"],
            reference_margin_n=_REPO.get_reference_margin(c, d, s, i)["reference_margin_n"],
            reference_margin_note=_REPO.get_reference_margin(c, d, s, i)["reference_margin_note"],
            reference_margin_explanation=_REPO.get_reference_margin(c, d, s, i)["reference_margin_explanation"],
            reference_margin_stale=_REPO.get_reference_margin(c, d, s, i)["reference_margin_stale"],
            reference_margin_low_sample=_REPO.get_reference_margin(c, d, s, i)["reference_margin_low_sample"],
            irrigation_lever_status=irr_lever,
            irrigation_counterpart_available=irr_counterpart,
            notes=None if yield_info["status"] == "observed" else "No valid positive yield surveyed for this combo."
        )
        valid_scenarios.append(scenario)

    # Check for specific requested combinations that were unobserved
    if norm_crops and norm_dist:
        for c in norm_crops:
            if not c:
                continue
            crop_dist_combos = combos_df[(combos_df["Crop"] == c) & (combos_df["District"] == norm_dist)]
            if len(crop_dist_combos) == 0:
                skipped_scenarios.append(SkippedScenario(
                    crop=c,
                    district=norm_dist,
                    season=norm_season or "all",
                    irrigation_type=norm_irr or "all",
                    reason=(
                        f"Crop '{c}' has no empirical field survey history for district '{norm_dist}' "
                        f"in Department of Agriculture records (coc_model_ready.csv)."
                    )
                ))
            elif norm_season:
                crop_season_combos = crop_dist_combos[crop_dist_combos["Season"] == norm_season]
                if len(crop_season_combos) == 0:
                    skipped_scenarios.append(SkippedScenario(
                        crop=c,
                        district=norm_dist,
                        season=norm_season,
                        irrigation_type=norm_irr or "all",
                        reason=(
                            f"Crop '{c}' was observed in district '{norm_dist}', but never during the '{norm_season}' season."
                        )
                    ))
                elif norm_irr:
                    crop_irr_combos = crop_season_combos[crop_season_combos["Irrigation_Type"] == norm_irr]
                    if len(crop_irr_combos) == 0:
                        skipped_scenarios.append(SkippedScenario(
                            crop=c,
                            district=norm_dist,
                            season=norm_season,
                            irrigation_type=norm_irr,
                            reason=(
                                f"Crop '{c}' in '{norm_dist}' ({norm_season}) has no observed history under '{norm_irr}' irrigation."
                            )
                        ))

    return valid_scenarios, skipped_scenarios, candidate_metadata
