"""
LLM Agent Tools Layer (agent/llm_agent/tools.py)
================================================
Thin wrappers over /agent/optimizer/ (v2.2.1) and /agent/tools/ functions,
exposing strict JSON schemas for tool-calling LLMs.

The LLM orchestrates and explains; it is NEVER the source of any number.
Field names are derived strictly from /agent/optimizer/output_schema.json.
"""

from typing import Dict, Any, List, Optional
import json

from agent.tools.normalizer import (
    normalize_crop,
    normalize_district,
    normalize_season,
    normalize_zone,
    to_cost_crop,
    to_price_vegetable,
    to_calendar_crop,
    get_district_default_zone,
)
from agent.optimizer import (
    optimize_cropping_plan,
    benchmark_cost as optimizer_benchmark_cost,
    enumerate_scenarios,
    resolve_harvest_window,
    get_tier_a_price_seasonality,
    NOT_SUPPORTED_LEVERS,
)
from agent.tools.calendar_tool import get_crop_calendar

# Guard against uninitialized benchmark bias constant in frozen optimizer module
import agent.optimizer.benchmark
if not hasattr(agent.optimizer.benchmark, "COST_BIAS_NOTE_TIER_B"):
    setattr(agent.optimizer.benchmark, "COST_BIAS_NOTE_TIER_B", 1.0)



def normalize_irrigation(irr: Optional[str]) -> str:
    """Map user/LLM irrigation variations to DOA regime ('Irrigated' or 'Rainfed')."""
    if not irr:
        return "Irrigated"
    irr_low = irr.strip().lower()
    if irr_low in {'unspecified', 'unknown', 'not recorded', 'not specified'}:
        return 'Unspecified'
    if any(k in irr_low for k in ["rain", "rf", "fed"]):
        return "Rainfed"
    return "Irrigated"


# =============================================================================
# 1. TOOL IMPLEMENTATIONS
# =============================================================================

def list_supported_options(district: str) -> Dict[str, Any]:
    """
    Lists crops, cultivation seasons, and irrigation regimes empirically surveyed
    in Department of Agriculture records for the given district.
    """
    norm_dist = normalize_district(district)
    valid, skipped, candidate_meta = enumerate_scenarios(district=norm_dist)

    crops = candidate_meta.get("candidate_crops", [])
    seasons = sorted(list(set(s.season for s in valid))) if valid else ["Maha", "Yala"]
    regimes = sorted(list(set(s.irrigation_type for s in valid))) if valid else ["Irrigated", "Rainfed", "Unspecified"]

    return {
        "status": "success",
        "district": norm_dist or district,
        "candidate_crops": crops,
        "supported_crops": crops,
        "observed_seasons": seasons,
        "seasons": seasons,
        "observed_irrigation_regimes": regimes,
        "total_observed_scenarios": len(valid),
        "suitability_disclaimer": (
            candidate_meta.get("suitability_disclaimer")
            or "'Not observed' in Department of Agriculture historical surveys does not necessarily mean "
               "agronomically 'unsuitable', but reflects survey coverage limitations."
        )
    }


def estimate_cost(crop: str, district: str, season: str, irrigation: str = 'Irrigated',
                  area_acres: float = 1.0, reference_year: int = 2025, usd_lkr_rate: float = 310.0) -> Dict[str, Any]:
    """Use the exact application Cost Estimator engine, independent of calendars."""
    from agent.engine_tools import estimate_cost as engine_estimate
    return engine_estimate(crop, district, season, normalize_irrigation(irrigation), area_acres,
                           reference_year, usd_lkr_rate)



def compare_scenarios(district: str, season: Optional[str] = None) -> Dict[str, Any]:
    """
    Compares and ranks observed agricultural scenarios for a district and season
    by reference survey margins, returning separate ranked and not_rankable lists.
    """
    norm_dist = normalize_district(district)
    norm_season = normalize_season(season) if season else None

    plan = optimize_cropping_plan(district=norm_dist, season=norm_season)

    ranked_out = []
    for s in plan.get("ranked", []):
        ranked_out.append({
            "rank": s.get("rank"),
            "crop": s.get("crop"),
            "district": s.get("district"),
            "season": s.get("season"),
            "irrigation_type": s.get("irrigation_type"),
            "reference_margin_latest_lkr": s.get("reference_margin_latest_lkr"),
            "reference_margin_year": s.get("reference_margin_year"),
            "reference_margin_n": s.get("reference_margin_n"),
            "reference_margin_note": s.get("reference_margin_note"),
            "typical_cost_estimate_lkr": s.get("typical_cost_estimate_lkr"),
            "interval_low": s.get("interval_low"),
            "interval_high": s.get("interval_high"),
            "break_even_price_adjusted_lkr_kg": s.get("break_even_price_adjusted_lkr_kg"),
            "ranking_basis": s.get("ranking_basis")
        })

    not_rankable_out = []
    for s in plan.get("not_rankable", []):
        not_rankable_out.append({
            "crop": s.get("crop"),
            "district": s.get("district"),
            "season": s.get("season"),
            "irrigation_type": s.get("irrigation_type"),
            "not_rankable_reason": s.get("not_rankable_reason"),
            "reference_margin_latest_lkr": s.get("reference_margin_latest_lkr"),
            "reference_margin_year": s.get("reference_margin_year"),
            "reference_margin_n": s.get("reference_margin_n"),
            "predicted_economic_cost_lkr": s.get("predicted_cost", {}).get("economic_cost", {}).get("total_lkr"),
            "typical_cost_estimate_lkr": s.get("typical_cost_estimate_lkr"),
            "break_even_price_adjusted_lkr_kg": s.get("break_even_price_adjusted_lkr_kg"),
            "latest_observed_farm_gate_price": s.get("latest_observed_farm_gate_price"),
            "latest_observed_price_year": s.get("latest_observed_price_year")
        })

    return {
        "status": "success",
        "district": norm_dist or district,
        "season": norm_season,
        "ranking_validated": plan.get("ranking_validated", False),
        "ranking_validated_reason": plan.get("ranking_validated_reason"),
        "reference_years_used": plan.get("reference_years_used", []),
        "ranked": ranked_out,
        "not_rankable": not_rankable_out,
        "total_ranked_count": len(ranked_out),
        "total_not_rankable_count": len(not_rankable_out),
        "candidate_crops": plan.get("candidate_set", {}).get("candidate_crops", []),
        "suitability_disclaimer": plan.get("candidate_set", {}).get("suitability_disclaimer")
    }


def benchmark_cost(
    crop: str,
    district: str,
    season: str,
    reported_cost: float,
    irrigation: str = "Irrigated",
    area_acres: float = 1.0
) -> Dict[str, Any]:
    """
    Benchmarks a farmer's reported expenditure against empirical cost intervals,
    classifying expenditure as 'below', 'inside', or 'above'.
    """
    norm_irr = normalize_irrigation(irrigation)
    res = optimizer_benchmark_cost(
        crop=crop,
        district=district,
        season=season,
        reported_cost=float(reported_cost),
        irrigation_type=norm_irr,
        area_acres=float(area_acres)
    )

    return {
        "status": res.get("status"),
        "crop": res.get("crop"),
        "district": res.get("district"),
        "season": res.get("season"),
        "irrigation_type": res.get("irrigation_type"),
        "reported_cost_per_acre_lkr": res.get("reported_cost_per_acre_lkr"),
        "predicted_cost_per_acre_lkr": res.get("predicted_cost_per_acre_lkr"),
        "typical_cost_estimate_lkr": res.get("typical_cost_estimate_lkr"),
        "typical_cost_per_acre_lkr": res.get("typical_cost_per_acre_lkr"),
        "area_acres": res.get("area_acres"),
        "cost_reading_note": res.get("cost_reading_note"),
        "classification": res.get("classification"),
        "interval_low": res.get("interval_low"),
        "interval_high": res.get("interval_high"),
        "interval_coverage_note": res.get("interval_coverage_note"),
        "advice": res.get("advice"),
        "delta_from_predicted_pct": res.get("delta_from_predicted_pct")
    }


def get_price_seasonality(crop: str) -> Dict[str, Any]:
    """
    Retrieves historical retail price seasonality patterns across the calendar year
    for Tier A commercial vegetables.
    """
    norm_crop = normalize_crop(crop)
    data = get_tier_a_price_seasonality(norm_crop)
    if not data or not data.get("monthly_seasonality"):
        return {
            "status": "not_supported",
            "crop": norm_crop,
            "message": f"Historical monthly price seasonality index is only computed for the 9 Tier A commercial vegetables. Crop '{crop}' does not have a seasonal index."
        }
    return {
        "status": "success",
        "crop": data.get("crop"),
        "commodity_name": data.get("commodity_name"),
        "peak_retail_month": data.get("peak_retail_month"),
        "peak_months": [data.get("peak_retail_month")],
        "lowest_retail_month": data.get("lowest_retail_month"),
        "monthly_seasonality": data.get("monthly_seasonality"),
        "source": data.get("source"),
    }



def get_planting_window(
    crop: str,
    zone: Optional[str] = None,
    district: Optional[str] = None,
    season: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves official Department of Agriculture planting/harvest windows and variety maturity data.
    """
    norm_crop = normalize_crop(crop)
    norm_dist = normalize_district(district) if district else None
    norm_season = normalize_season(season) if season else "Maha"

    window, month, status, maturity = resolve_harvest_window(norm_crop, norm_dist or "Anuradhapura", norm_season)

    if norm_crop == "Green Chilli":
        return {
            "status": "calendar_supported",
            "crop": "Green Chilli",
            "district": norm_dist,
            "season": norm_season,
            "harvest_window": window,
            "target_harvest_month": month,
            "window_status": status,
            "maturity_data": maturity
        }

    # For other crops, DOA calendars provide agro-ecological zone planting guidelines
    cal_zone = zone or (get_district_default_zone(norm_dist) if norm_dist else None)
    cal_res = get_crop_calendar(norm_crop, cal_zone or "Low Country Dry Zone")

    return {
        "status": "agronomic_guidelines_only",
        "crop": norm_crop,
        "zone": cal_zone,
        "start_month": month or (10 if norm_season == "Maha" else 4),
        "harvest_window": window,
        "window_status": status,
        "calendar_notes": cal_res.planting_window if hasattr(cal_res, "planting_window") else str(cal_res)
    }


def explain_limits() -> Dict[str, Any]:
    """
    Explains unsupported management levers (fertilizer reduction, district switching,
    week-level shifts) and boundary rules of the cost-optimization model.
    """
    levers_list = list(NOT_SUPPORTED_LEVERS.keys()) if isinstance(NOT_SUPPORTED_LEVERS, dict) else list(NOT_SUPPORTED_LEVERS)
    return {
        "status": "success",
        "unsupported_management_levers": NOT_SUPPORTED_LEVERS,
        "not_supported_levers": levers_list,
        "data_limitations": "DOA surveys are limited to observed districts, seasons, and macroeconomic aggregates.",
        "unobserved_combinations_policy": (
            "All unobserved combinations in coc_model_ready.csv are excluded; the assistant "
            "strictly refuses to extrapolate across unobserved crops, districts, or seasons."
        ),
        "suitability_disclaimer": (
            "'Not observed' in Department of Agriculture historical surveys does not necessarily mean "
            "agronomically 'unsuitable', but reflects survey coverage limitations."
        ),
        "zero_llm_arithmetic_principle": (
            "The assistant NEVER invents or calculates numbers via mental arithmetic. "
            "All estimates, typical costs, and break-even figures are derived strictly from precomputed tool results."
        ),
        "profit_display_policy": {
            "tier_a": "Reference only: Reports factual historical margins earned by surveyed farms. Never quotes simulated loss probabilities or P10/P50/P90 margins.",
            "tier_b": "Cost only: Strict cost analysis, cost benchmarking, and break-even analysis. Never states profit or margin."
        }
    }


# =============================================================================
# 2. TOOL EXECUTION REGISTRY
# =============================================================================

TOOL_REGISTRY = {
    "list_supported_options": list_supported_options,
    "estimate_cost": estimate_cost,
    "compare_scenarios": compare_scenarios,
    "benchmark_cost": benchmark_cost,
    "get_price_seasonality": get_price_seasonality,
    "get_planting_window": get_planting_window,
    "explain_limits": explain_limits,
}

def execute_tool(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Safely dispatches and executes a tool by name with keyword arguments."""
    func = TOOL_REGISTRY.get(name)
    if not func:
        return {"status": "error", "message": f"Tool '{name}' is not recognized."}
    try:
        return func(**arguments)
    except Exception as e:
        return {"status": "error", "message": f"Error executing tool '{name}': {str(e)}"}


# =============================================================================
# 3. JSON SCHEMAS FOR LLM TOOL-CALLING
# =============================================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "list_supported_options",
            "description": "Lists crops, cultivation seasons, and irrigation regimes empirically surveyed for a specific district in Department of Agriculture records.",
            "parameters": {
                "type": "object",
                "properties": {
                    "district": {
                        "type": "string",
                        "description": "District name in Sri Lanka (e.g. Badulla, Anuradhapura, Nuwara Eliya, Hambantota, Matale)"
                    }
                },
                "required": ["district"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "estimate_cost",
            "description": "Estimates expected cultivation costs, typical expenditure, 80% conformal interval, break-even prices, and reference margins for a single specific crop, district, and season. Requires crop, district, and season. DO NOT use if essential parameters (crop, district, season) are missing—ask a clarifying question instead.",
            "parameters": {
                "type": "object",
                "properties": {
                    "crop": {
                        "type": "string",
                        "description": "Target crop name (e.g. Tomato, Paddy, Maize, Big Onion, Green Chilli)"
                    },
                    "district": {
                        "type": "string",
                        "description": "Cultivation district name (e.g. Badulla, Anuradhapura)"
                    },
                    "season": {
                        "type": "string",
                        "enum": ["Maha", "Yala"],
                        "description": "Cultivation season: Maha (major) or Yala (minor)"
                    },
                    "irrigation": {
                        "type": "string",
                        "enum": ["Irrigated", "Rainfed", "Unspecified"],
                        "description": "Irrigation regime (default: Irrigated)"
                    },
                    "area_acres": {
                        "type": "number",
                        "description": "Cultivation land area in acres (default: 1.0)"
                    }
                },
                "required": ["crop", "district", "season"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_scenarios",
            "description": "Compares and ranks observed agricultural scenarios for a district and season by historical survey reference margins. Use when comparing crops, ranking cultivation options, or asking for the best crop to cultivate in a district.",
            "parameters": {
                "type": "object",
                "properties": {
                    "district": {
                        "type": "string",
                        "description": "District name (e.g. Badulla, Nuwara Eliya, Hambantota)"
                    },
                    "season": {
                        "type": "string",
                        "enum": ["Maha", "Yala"],
                        "description": "Optional cultivation season: Maha or Yala"
                    }
                },
                "required": ["district"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "benchmark_cost",
            "description": "Benchmarks a farmer's reported, already-spent expenditure against empirical survey cost intervals, classifying it as 'below', 'inside', or 'above' typical range. Use when the user states what they already spent or asks if a specific figure is normal, high, or low.",
            "parameters": {
                "type": "object",
                "properties": {
                    "crop": {
                        "type": "string",
                        "description": "Target crop name"
                    },
                    "district": {
                        "type": "string",
                        "description": "District name"
                    },
                    "season": {
                        "type": "string",
                        "enum": ["Maha", "Yala"],
                        "description": "Cultivation season (Maha or Yala)"
                    },
                    "reported_cost": {
                        "type": "number",
                        "description": "Farmer's reported cost per acre in LKR"
                    },
                    "irrigation": {
                        "type": "string",
                        "enum": ["Irrigated", "Rainfed", "Unspecified"],
                        "description": "Irrigation regime (default: Irrigated)"
                    },
                    "area_acres": {
                        "type": "number",
                        "description": "Cultivation area in acres (default: 1.0)"
                    }
                },
                "required": ["crop", "district", "season", "reported_cost"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_price_seasonality",
            "description": "Retrieves historical price seasonality patterns, peak price months, and low price months across the calendar year for crops. Use when the user asks when prices are highest, lowest, or seasonal price trends.",
            "parameters": {
                "type": "object",
                "properties": {
                    "crop": {
                        "type": "string",
                        "description": "Target commercial crop (e.g. Tomato, Carrot, Cabbage, Brinjal, Capsicum, Green Chilli, Paddy, Big Onion)"
                    }
                },
                "required": ["crop"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_planting_window",
            "description": "Retrieves official Department of Agriculture planting and harvest windows, recommended sowing dates, and variety maturity data. Use when the user asks when to plant or cultivate a crop in a district or zone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "crop": {
                        "type": "string",
                        "description": "Target crop name"
                    },
                    "zone": {
                        "type": "string",
                        "description": "Optional agro-ecological zone"
                    },
                    "district": {
                        "type": "string",
                        "description": "Optional district name"
                    },
                    "season": {
                        "type": "string",
                        "enum": ["Maha", "Yala"],
                        "description": "Optional season (Maha or Yala)"
                    }
                },
                "required": ["crop"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "explain_limits",
            "description": "Explains model boundaries and unsupported management levers (such as fertilizer reduction, district switching for price arbitrage, week-level planting date shifts on cost, chemical pesticide/insecticide recommendations, and ungrounded profit forecasts). Use whenever an unsupported lever or agronomic advice is requested.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]
