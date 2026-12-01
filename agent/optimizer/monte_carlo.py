"""
Monte Carlo Uncertainty Engine (agent/optimizer/monte_carlo.py)
=============================================================
Vectorized Monte Carlo simulation (N=5000, fixed seed) to propagate joint
uncertainties across log-space cultivation cost, produce prices, and crop yields.

Joint Empirical Sampling Model:
------------------------------
1. Tier B (Field Crops, Grains, Tubers):
   Yield and farm-gate produce price (Price_of_Produce) are bootstrapped as WHOLE
   SURVEY ROWS paired from Department of Agriculture field survey records within the
   same crop/district/season group (falling back to crop/district if N < 5).
   This explicitly preserves the empirical joint distribution and negative covariance
   between local yield shocks (gluts vs. shortfalls) and local farm-gate prices,
   avoiding ungrounded independence assumptions.

2. Tier A (Commercial Fresh Vegetables):
   Retail price is sampled from conformal multi-horizon forecast prediction intervals
   (or the 4-year seasonal mean `seasonal_mean_4yr` when harvest > 12 weeks).
   Farm-gate price transmission is sampled from empirical per-row ratios in
   joined_cost_price.csv. Farm-level yield is sampled from the empirical survey rows
   for the crop/district/season group. Yield and retail price are modeled via
   conditional transmission rather than direct row pairing because CBSL weekly retail
   bulletins (macro islandwide terminal index) and SEPC local farm surveys originate
   from distinct agencies and granularities.
"""

from typing import Optional, Dict, Any, List, Sequence
import numpy as np
from pydantic import BaseModel, Field, ConfigDict

from agent.optimizer.config import COST_DRAW_METHOD
from agent.optimizer.residuals import (
    CALIBRATION_LOG_RESIDUALS_TIER_A,
    CALIBRATION_LOG_RESIDUALS_TIER_B,
)

# Standard normal critical value for 80% two-sided prediction interval (alpha=0.20)
Z_80 = 1.2815515655446004


class MonteCarloResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_margin_lkr: float = Field(..., description="Mean simulated gross margin per acre in LKR")
    p10_margin_lkr: float = Field(..., description="10th percentile (conservative) margin per acre in LKR")
    p50_margin_lkr: float = Field(..., description="50th percentile (median) margin per acre in LKR")
    p90_margin_lkr: float = Field(..., description="90th percentile (optimistic) margin per acre in LKR")
    prob_negative_margin: float = Field(..., ge=0.0, le=1.0, description="Empirical probability of economic loss (margin < 0)")
    std_margin_lkr: float = Field(..., description="Standard deviation of simulated gross margins in LKR")
    n_simulations: int = Field(5000, description="Monte Carlo sample iterations")
    seed: int = Field(42, description="Random seed used for deterministic reproducibility")
    revenue_basis: str = Field(..., description="'farm_gate_adjusted' or 'historical_farm_gate_median'")
    cost_draw_method: str = Field("empirical_residual", description="Cost draw sampling method: 'empirical_residual' or 'lognormal'")
    independence_assumption_note: str = Field(
        "Tier B uses joint empirical bootstrapping of paired survey rows (yield and Price_of_Produce) "
        "to preserve empirical covariance. Tier A couples macro retail price forecast intervals with empirical "
        "farm-share transmission and local survey yields.",
        description="Documentation of the statistical joint/independence model"
    )


def simulate_margin_uncertainty(
    predicted_cost: float,
    cost_lower: float,
    cost_upper: float,
    price_point: float,
    price_lower: Optional[float] = None,
    price_upper: Optional[float] = None,
    price_samples: Optional[List[float]] = None,
    yield_point: float = 1.0,
    yield_samples: Optional[List[float]] = None,
    farm_share_samples: Optional[List[float]] = None,
    farm_share_point: Optional[float] = None,
    paired_rows: Optional[List[Dict[str, Any]]] = None,
    area_acres: float = 1.0,
    is_tier_a: bool = True,
    n_simulations: int = 5000,
    seed: int = 42,
    cost_draw_method: Optional[str] = None,
    tier_residuals: Optional[Sequence[float]] = None
) -> Dict[str, Any]:
    """
    Simulates gross margin distribution per acre via Monte Carlo sampling.

    Parameters:
    - predicted_cost: Point estimate of cultivation cost (LKR/acre)
    - cost_lower: 80% lower prediction bound for cost (LKR/acre)
    - cost_upper: 80% upper prediction bound for cost (LKR/acre)
    - price_point: Point estimate of produce price (LKR/kg)
    - price_lower: 80% lower conformal bound for price (LKR/kg, Tier A)
    - price_upper: 80% upper conformal bound for price (LKR/kg, Tier A)
    - price_samples: Empirical survey prices for Tier B crops
    - yield_point: Point estimate of yield (kg/acre)
    - yield_samples: Empirical yield observations for the crop/district/season group
    - farm_share_samples: Per-row transmission ratios from joined_cost_price.csv (Tier A)
    - farm_share_point: Median farm share percentage (Tier A)
    - is_tier_a: True for Tier A (commercial vegetables), False for Tier B (grains/tubers)
    - n_simulations: Sample count (default N=5000)
    - seed: Fixed RNG seed (default 42)
    - cost_draw_method: 'empirical_residual' (default) or 'lognormal' (legacy)
    - tier_residuals: Optional custom sequence of log residuals r = ln(realized / predicted)

    Returns:
    - Structured dictionary conforming to MonteCarloResult schema.
    """
    if predicted_cost <= 0 or cost_lower <= 0 or cost_upper <= 0:
        raise ValueError(f"Cultivation costs must be strictly positive: predicted={predicted_cost}, lower={cost_lower}, upper={cost_upper}")
    if yield_point <= 0:
        raise ValueError(f"Yield must be strictly positive: yield_point={yield_point}")
    if price_point <= 0:
        raise ValueError(f"Price point must be positive: price_point={price_point}")

    rng = np.random.default_rng(seed)

    # 1. Cost Sampling
    active_cost_draw_method = cost_draw_method or COST_DRAW_METHOD

    if active_cost_draw_method == "empirical_residual":
        # Draw cost = predicted * exp(r), where r is bootstrapped from live-aligned log residuals
        # of the same tier (expanding window, fixed seed), preserving center and skew of actual errors.
        residuals = tier_residuals if (tier_residuals is not None and len(tier_residuals) > 0) else (
            CALIBRATION_LOG_RESIDUALS_TIER_A if is_tier_a else CALIBRATION_LOG_RESIDUALS_TIER_B
        )
        sim_r = rng.choice(residuals, size=n_simulations, replace=True)
        sim_costs = predicted_cost * np.exp(sim_r)
    else:
        # Legacy lognormal sampling
        log_cost_point = np.log(predicted_cost)
        log_cost_lower = np.log(max(1.0, cost_lower))
        log_cost_upper = np.log(max(log_cost_lower + 0.01, cost_upper))

        sigma_log_cost = (log_cost_upper - log_cost_lower) / (2.0 * Z_80)
        if sigma_log_cost <= 0:
            sigma_log_cost = 0.15

        sim_log_costs = rng.normal(loc=log_cost_point, scale=sigma_log_cost, size=n_simulations)
        sim_costs = np.exp(sim_log_costs)

    # 2. Revenue Sampling (Tier A vs Tier B)
    if is_tier_a:
        revenue_basis = "farm_gate_adjusted"
        # Yield sampling for Tier A from empirical group observations
        if yield_samples and len(yield_samples) > 0:
            sim_yields = rng.choice(yield_samples, size=n_simulations, replace=True) * area_acres
            if len(yield_samples) > 1:
                jitter = rng.normal(loc=0.0, scale=float(np.std(yield_samples)) * 0.10 * area_acres, size=n_simulations)
                sim_yields = np.maximum(1.0, sim_yields + jitter)
        else:
            sim_yields = np.full(n_simulations, yield_point * area_acres)

        # Sample retail price from conformal interval
        p_lo = max(0.0, price_lower if price_lower is not None else price_point * 0.8)
        p_hi = max(p_lo + 0.01, price_upper if price_upper is not None else price_point * 1.2)
        sigma_price = (p_hi - p_lo) / (2.0 * Z_80)
        if sigma_price <= 0:
            sigma_price = price_point * 0.10

        sim_retail_prices = rng.normal(loc=price_point, scale=sigma_price, size=n_simulations)
        sim_retail_prices = np.maximum(0.0, sim_retail_prices)

        # Sample farm share from per-row ratio distribution in joined_cost_price.csv
        if farm_share_samples and len(farm_share_samples) > 0:
            sim_ratios = rng.choice(farm_share_samples, size=n_simulations, replace=True) / 100.0
        elif farm_share_point is not None and farm_share_point > 0:
            sim_ratios = np.full(n_simulations, farm_share_point / 100.0)
        else:
            sim_ratios = np.ones(n_simulations)
            revenue_basis = "retail-price-based"

        sim_farm_prices = sim_retail_prices * sim_ratios
        sim_revenues = sim_yields * sim_farm_prices

    else:
        # Tier B: Joint empirical bootstrapping of paired survey rows (yield and Price_of_Produce)
        revenue_basis = "historical_farm_gate_median"
        if paired_rows and len(paired_rows) > 0:
            sim_indices = rng.choice(len(paired_rows), size=n_simulations, replace=True)
            sim_yields = np.array([paired_rows[idx]["yield_kg_ac"] for idx in sim_indices], dtype=float) * area_acres
            sim_farm_prices = np.array([paired_rows[idx]["price_of_produce"] for idx in sim_indices], dtype=float)
            sim_revenues = sim_yields * sim_farm_prices
        else:
            # Fallback if paired rows not directly supplied (e.g. legacy test calls)
            if yield_samples and len(yield_samples) > 0:
                sim_yields = rng.choice(yield_samples, size=n_simulations, replace=True) * area_acres
            else:
                sim_yields = np.full(n_simulations, yield_point * area_acres)

            if price_samples and len(price_samples) > 0:
                sim_farm_prices = rng.choice(price_samples, size=n_simulations, replace=True)
            else:
                sim_farm_prices = rng.normal(loc=price_point, scale=price_point * 0.15, size=n_simulations)
                sim_farm_prices = np.maximum(0.0, sim_farm_prices)
            sim_revenues = sim_yields * sim_farm_prices

    # 3. Gross Margin Simulation: Margin = (Yield x Farm Price) - Cost
    sim_margins = sim_revenues - sim_costs

    # 5. Summary Statistics
    expected_margin = float(np.mean(sim_margins))
    p10_margin = float(np.percentile(sim_margins, 10))
    p50_margin = float(np.percentile(sim_margins, 50))
    p90_margin = float(np.percentile(sim_margins, 90))
    prob_negative = float(np.mean(sim_margins < 0))
    std_margin = float(np.std(sim_margins))

    result = MonteCarloResult(
        expected_margin_lkr=round(expected_margin, 2),
        p10_margin_lkr=round(p10_margin, 2),
        p50_margin_lkr=round(p50_margin, 2),
        p90_margin_lkr=round(p90_margin, 2),
        prob_negative_margin=round(prob_negative, 4),
        std_margin_lkr=round(std_margin, 2),
        n_simulations=n_simulations,
        seed=seed,
        revenue_basis=revenue_basis,
        cost_draw_method=active_cost_draw_method
    )

    return result.model_dump()
