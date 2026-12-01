"""
Aswenna AI Agent Tool Layer (agent/tools)
========================================
Exposes five standardized, typed, production-ready tools for the Cost-Optimization Agent:
1. predict_cost(crop, district, season, area_acres, ...)
2. forecast_price(crop, harvest_month, district, ...)
3. get_crop_calendar(crop, zone)
4. estimate_logistics(harvest_kg, farm_district, ...)
5. compute_profit(cost, price, yield_kg, ...)

Includes shared name normalization and JSON schemas for LLM tool calling.
"""

from agent.tools.cost_tool import predict_cost, CostPredictionInput, CostPredictionOutput
from agent.tools.price_tool import forecast_price, PriceForecastInput, PriceForecastOutput
from agent.tools.calendar_tool import get_crop_calendar, CropCalendarInput, CropCalendarOutput
from agent.tools.logistics_tool import estimate_logistics, LogisticsInput, LogisticsOutput
from agent.tools.profit_tool import compute_profit, ProfitInput, ProfitOutput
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
from agent.tools.schemas import get_all_tool_schemas, TOOL_SCHEMAS

__all__ = [
    "predict_cost",
    "forecast_price",
    "get_crop_calendar",
    "estimate_logistics",
    "compute_profit",
    "normalize_crop",
    "normalize_district",
    "normalize_season",
    "normalize_zone",
    "to_cost_crop",
    "to_price_vegetable",
    "to_calendar_crop",
    "get_district_default_zone",
    "get_all_tool_schemas",
    "TOOL_SCHEMAS",
    "CostPredictionInput",
    "CostPredictionOutput",
    "PriceForecastInput",
    "PriceForecastOutput",
    "CropCalendarInput",
    "CropCalendarOutput",
    "LogisticsInput",
    "LogisticsOutput",
    "ProfitInput",
    "ProfitOutput",
]
