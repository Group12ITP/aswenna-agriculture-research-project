"""
Tool Calling JSON Schemas for LLM Integration (agent/tools/schemas.py)
=====================================================================
Provides standard OpenAI / Anthropic / Gemini compatible function call
JSON schemas for all 5 Aswenna decision support tools.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional

TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "name": "predict_cost",
        "description": (
            "Predicts agricultural cultivation expenditure for Sri Lankan smallholders based on Department of Agriculture "
            "historical field surveys (2014-2025). Returns point estimate, 80% prediction interval in LKR, and labor/materials/machinery "
            "cost breakdown. Returns an error if the crop-district combination has no historical survey data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "crop": {
                    "type": "string",
                    "description": "Target crop name in English or Sinhala (e.g., 'Tomato', 'Carrot', 'Paddy', 'Potato', 'තක්කාලි')."
                },
                "district": {
                    "type": "string",
                    "description": "Agrarian district or project area (e.g., 'Badulla', 'Nuwara Eliya', 'Anuradhapura')."
                },
                "season": {
                    "type": "string",
                    "enum": ["Maha", "Yala"],
                    "description": "Cultivation season: 'Maha' (major monsoon) or 'Yala' (minor monsoon)."
                },
                "area_acres": {
                    "type": "number",
                    "minimum": 0.01,
                    "default": 1.0,
                    "description": "Cultivation land area in acres (default: 1.0)."
                },
                "irrigation_type": {
                    "type": "string",
                    "enum": ["Irrigated", "Rainfed", "Unspecified"],
                    "description": "Water regime. If omitted, automatically selects the empirical regime for the district."
                },
                "reference_year": {
                    "type": "integer",
                    "default": 2025,
                    "description": "Cultivation baseline year (default: 2025)."
                },
                "usd_lkr_rate": {
                    "type": "number",
                    "default": 300.73,
                    "description": "LKR/USD exchange rate anchor (default: 300.73)."
                }
            },
            "required": ["crop", "district", "season"]
        }
    },
    {
        "name": "forecast_price",
        "description": (
            "Forecasts weekly retail market prices for Sri Lankan vegetables using multi-horizon time-series models "
            "(Lasso, AutoARIMA, CatBoost, Transformer) trained on Central Bank price bulletins (2017-2026). "
            "Returns expected price and 80% conformal confidence bounds in LKR/kg. Note: Market prices are national "
            "retail benchmarks and do not vary by district. Returns an error if the crop is not one of the 32 tracked vegetables."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "crop": {
                    "type": "string",
                    "description": "Vegetable variety in English or Sinhala (e.g., 'Tomato', 'Carrot', 'Brinjal', 'Green Chilli', 'වම්බටු')."
                },
                "harvest_month": {
                    "type": ["integer", "string"],
                    "description": "Expected harvest month (e.g., 9, 'September', '2026-09') or forecast horizon (1, 4, 8, 12)."
                },
                "district": {
                    "type": "string",
                    "description": "Optional agrarian district (informational only; price forecasts are national benchmarks)."
                },
                "horizon_weeks": {
                    "type": "integer",
                    "enum": [1, 4, 8, 12],
                    "description": "Optional explicit forecast horizon in weeks (1, 4, 8, or 12)."
                }
            },
            "required": ["crop", "harvest_month"]
        }
    },
    {
        "name": "get_crop_calendar",
        "description": (
            "Retrieves verified Department of Agriculture (DOA) / AFACI crop calendar for a crop and agro-climatic zone. "
            "Provides recommended planting windows (month and week), verified high-yielding varieties, maturity duration, "
            "field operations schedule, fertilizer dosages, and pest risks. "
            "STRICT POLICY: Never falls back across zones. Returns an error if no calendar exists for that crop or zone."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "crop": {
                    "type": "string",
                    "description": "Crop name in English or Sinhala (e.g., 'Paddy', 'Potato', 'Green Chilli', 'Big Onion', 'Maize', 'වී')."
                },
                "zone": {
                    "type": "string",
                    "enum": ["dry", "intermediate", "wet"],
                    "description": "Agro-ecological zone: 'dry', 'intermediate', or 'wet'."
                }
            },
            "required": ["crop", "zone"]
        }
    },
    {
        "name": "estimate_logistics",
        "description": (
            "Estimates harvest road transport logistics, round trips, fuel volume, wear deductions, and market terminal gate fees "
            "to transport produce from an agrarian district to a Dedicated Economic Centre (e.g. Dambulla, Keppetipola, Meegoda). "
            "Returns total transport cost in LKR and per-kg transport deduction."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "harvest_kg": {
                    "type": "number",
                    "minimum": 1.0,
                    "description": "Total fresh produce harvest weight to transport in kilograms (must be > 0)."
                },
                "farm_district": {
                    "type": "string",
                    "description": "Origin agrarian district of the farm (e.g., 'Badulla', 'Anuradhapura', 'Matale')."
                },
                "target_economic_centre": {
                    "type": "string",
                    "description": "Destination Dedicated Economic Centre (e.g., 'Keppetipola Economic Centre', 'Dambulla Dedicated Economic Centre'). If omitted, selects the primary local/regional hub."
                },
                "vehicle_type": {
                    "type": "string",
                    "default": "dimo_batta_ht2",
                    "description": "Vehicle fleet type (e.g. 'dimo_batta_ht2', 'dimo_batti', 'bajaj_re_petrol', 'shared_lorry'). Defaults to DIMO Batta 1-ton workhorse."
                },
                "diesel_price_lkr": {
                    "type": "number",
                    "default": 315.0,
                    "description": "Diesel pump tariff per liter (default: 315.0 LKR/L)."
                },
                "petrol_price_lkr": {
                    "type": "number",
                    "default": 360.0,
                    "description": "Petrol pump tariff per liter (default: 360.0 LKR/L)."
                },
                "custom_distance_km": {
                    "type": "number",
                    "description": "Optional road distance override in km (one-way)."
                }
            },
            "required": ["harvest_kg", "farm_district"]
        }
    },
    {
        "name": "compute_profit",
        "description": (
            "Computes net profit, profit margin percentage, break-even price per kg, break-even yield, and risk-adjusted "
            "conservative/optimistic profit bounds by joining cultivation cost, market price forecast, yield volume, "
            "post-harvest sorting loss, and logistics deductions."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "cost": {
                    "type": ["number", "object"],
                    "description": "Total cultivation cost in LKR (either a float amount or the result object from predict_cost)."
                },
                "price": {
                    "type": ["number", "object"],
                    "description": "Expected produce price in LKR/kg (either a float price or the result object from forecast_price)."
                },
                "yield_kg": {
                    "type": "number",
                    "minimum": 1.0,
                    "description": "Total expected harvest weight in kilograms."
                },
                "post_harvest_loss_pct": {
                    "type": "number",
                    "default": 0.0,
                    "minimum": 0.0,
                    "maximum": 50.0,
                    "description": "Post-harvest handling and sorting loss percentage (default: 0.0%)."
                },
                "logistics_cost": {
                    "type": ["number", "object"],
                    "default": 0.0,
                    "description": "Total transport cost in LKR (either a float amount or the result object from estimate_logistics)."
                }
            },
            "required": ["cost", "price", "yield_kg"]
        }
    }
]


def get_all_tool_schemas() -> List[Dict[str, Any]]:
    """Returns the list of tool schemas for LLM tool calling."""
    return TOOL_SCHEMAS


def export_schemas_json(target_path: Optional[Path] = None) -> Path:
    """Exports tool schemas to a JSON file."""
    if target_path is None:
        target_path = Path(__file__).resolve().parent / "tool_schemas.json"
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(TOOL_SCHEMAS, f, indent=2)
    return target_path


# Export JSON file on import
try:
    export_schemas_json()
except Exception:
    pass
