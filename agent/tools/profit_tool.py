"""
Farmer Profit Computation Tool (agent/tools/profit_tool.py)
===========================================================
Computes agricultural net margins, gross revenues, break-even thresholds,
and uncertainty-aware profit ranges by joining cultivation costs, market price forecasts,
harvest yields, post-harvest losses, and transport deductions.
"""

from typing import Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator, ConfigDict


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class ProfitInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cost: Union[float, Dict[str, Any]] = Field(
        ...,
        description="Cultivation expenditure in LKR (either a float amount or the structured object from predict_cost)"
    )
    price: Union[float, Dict[str, Any]] = Field(
        ...,
        description="Expected market price in LKR/kg (either a float price or the structured object from forecast_price)"
    )
    yield_kg: float = Field(
        ...,
        gt=0.0,
        description="Total expected harvest volume in kilograms (must be > 0)"
    )
    post_harvest_loss_pct: float = Field(
        0.0,
        ge=0.0,
        le=50.0,
        description="Post-harvest sorting and handling loss percentage (0.0 to 50.0%)"
    )
    logistics_cost: Union[float, Dict[str, Any]] = Field(
        0.0,
        description="Transport deduction in LKR (either a float amount or the structured object from estimate_logistics)"
    )


class ProfitOutput(BaseModel):
    status: str = "success"
    gross_revenue_lkr: float
    total_expenditure_lkr: float
    cultivation_cost_lkr: float
    logistics_cost_lkr: float
    net_profit_lkr: float
    lower_range_lkr: Optional[float] = None
    upper_range_lkr: Optional[float] = None
    profit_margin_pct: float
    break_even_price_lkr_per_kg: float
    break_even_yield_kg: float
    marketable_yield_kg: float
    post_harvest_loss_kg: float
    units: Dict[str, str] = {
        "monetary": "LKR",
        "yield": "kg",
        "price": "LKR/kg"
    }
    source: str = "Aswenna Profit Advisory Accounting Identity"


# =============================================================================
# TOOL FUNCTION
# =============================================================================

def compute_profit(
    cost: Union[float, Dict[str, Any]],
    price: Union[float, Dict[str, Any]],
    yield_kg: float,
    post_harvest_loss_pct: float = 0.0,
    logistics_cost: Union[float, Dict[str, Any]] = 0.0
) -> Dict[str, Any]:
    """
    Computes comprehensive smallholder farmer net economic profit, margin, and break-even thresholds.

    Parameters:
    - cost: Cultivation cost (float LKR or output from predict_cost)
    - price: Produce price (float LKR/kg or output from forecast_price)
    - yield_kg: Harvest quantity in kilograms (> 0)
    - post_harvest_loss_pct: Percentage loss during grading/transport (default 0.0)
    - logistics_cost: Transport expenditure (float LKR or output from estimate_logistics)

    Returns structured net profit point estimate, break-even metrics, and risk-adjusted profit bounds.
    """
    # 1. Pydantic validation
    try:
        validated_input = ProfitInput(
            cost=cost,
            price=price,
            yield_kg=yield_kg,
            post_harvest_loss_pct=post_harvest_loss_pct,
            logistics_cost=logistics_cost
        )
    except Exception as e:
        return {
            "status": "error",
            "error_code": "VALIDATION_ERROR",
            "message": str(e)
        }

    # 2. Extract Cost metrics
    cost_val = validated_input.cost
    cost_lower = None
    cost_upper = None

    if isinstance(cost_val, dict):
        if cost_val.get("status") == "error":
            return cost_val
        cost_point = float(cost_val.get("total_cost_lkr", cost_val.get("cost_per_acre_lkr", 0.0)))
        cost_lower = float(cost_val["lower_range_lkr"]) if "lower_range_lkr" in cost_val else None
        cost_upper = float(cost_val["upper_range_lkr"]) if "upper_range_lkr" in cost_val else None
    else:
        cost_point = float(cost_val)

    if cost_point < 0:
        return {
            "status": "error",
            "error_code": "INVALID_COST",
            "message": f"Cultivation cost cannot be negative ({cost_point} LKR)."
        }

    # 3. Extract Price metrics
    price_val = validated_input.price
    price_lower = None
    price_upper = None

    if isinstance(price_val, dict):
        if price_val.get("status") == "error":
            return price_val
        price_point = float(price_val.get("point_estimate_lkr", 0.0))
        price_lower = float(price_val["lower_range_lkr"]) if "lower_range_lkr" in price_val else None
        price_upper = float(price_val["upper_range_lkr"]) if "upper_range_lkr" in price_val else None
    else:
        price_point = float(price_val)

    if price_point < 0:
        return {
            "status": "error",
            "error_code": "INVALID_PRICE",
            "message": f"Market price cannot be negative ({price_point} LKR/kg)."
        }

    # 4. Extract Logistics cost
    log_val = validated_input.logistics_cost
    if isinstance(log_val, dict):
        if log_val.get("status") == "error":
            return log_val
        log_point = float(log_val.get("total_logistics_cost_lkr", 0.0))
    else:
        log_point = float(log_val)

    if log_point < 0:
        log_point = 0.0

    # 5. Core Accounting Computations
    total_harvest = float(validated_input.yield_kg)
    loss_rate = float(validated_input.post_harvest_loss_pct) / 100.0
    loss_kg = round(total_harvest * loss_rate, 2)
    marketable_yield = round(total_harvest - loss_kg, 2)

    gross_revenue = round(marketable_yield * price_point, 2)
    total_expenditure = round(cost_point + log_point, 2)
    net_profit = round(gross_revenue - total_expenditure, 2)

    profit_margin = round((net_profit / gross_revenue * 100.0), 2) if gross_revenue > 0 else 0.0
    break_even_price = round(total_expenditure / marketable_yield, 2) if marketable_yield > 0 else 0.0
    break_even_yield = round(total_expenditure / price_point, 2) if price_point > 0 else 0.0

    # 6. Uncertainty Propagation (Intervals)
    lower_profit = None
    upper_profit = None

    p_low = price_lower if price_lower is not None else price_point
    p_high = price_upper if price_upper is not None else price_point
    c_low = cost_lower if cost_lower is not None else cost_point
    c_high = cost_upper if cost_upper is not None else cost_point

    if (price_lower is not None or cost_upper is not None):
        # Conservative / Worst-case bound: lower price and upper cost
        lower_profit = round((marketable_yield * p_low) - (c_high + log_point), 2)
    if (price_upper is not None or cost_lower is not None):
        # Optimistic / Best-case bound: higher price and lower cost
        upper_profit = round((marketable_yield * p_high) - (c_low + log_point), 2)

    output = ProfitOutput(
        gross_revenue_lkr=gross_revenue,
        total_expenditure_lkr=total_expenditure,
        cultivation_cost_lkr=cost_point,
        logistics_cost_lkr=log_point,
        net_profit_lkr=net_profit,
        lower_range_lkr=lower_profit,
        upper_range_lkr=upper_profit,
        profit_margin_pct=profit_margin,
        break_even_price_lkr_per_kg=break_even_price,
        break_even_yield_kg=break_even_yield,
        marketable_yield_kg=marketable_yield,
        post_harvest_loss_kg=loss_kg,
        source="Aswenna Profit Advisory Accounting Identity"
    )

    return output.model_dump()
