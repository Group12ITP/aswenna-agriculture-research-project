"""
Aswenna Deterministic Cost-Optimization Agent Package (agent/optimizer)
======================================================================
Provides empirical cropping plan optimization, farmer cost benchmarking,
scenario enumeration, Tier A harvest-month price seasonality, and Monte Carlo
uncertainty propagation grounded strictly in Department of Agriculture survey data
and trained machine learning pipelines.
"""

from agent.optimizer.optimizer import optimize_cropping_plan, NOT_SUPPORTED_LEVERS
from agent.optimizer.benchmark import benchmark_cost, benchmark_farmer_cost
from agent.optimizer.scenarios import enumerate_scenarios, resolve_harvest_window
from agent.optimizer.monte_carlo import simulate_margin_uncertainty
from agent.optimizer.seasonality import get_tier_a_price_seasonality

__all__ = [
    "optimize_cropping_plan",
    "benchmark_cost",
    "benchmark_farmer_cost",
    "get_tier_a_price_seasonality",
    "enumerate_scenarios",
    "resolve_harvest_window",
    "simulate_margin_uncertainty",
    "NOT_SUPPORTED_LEVERS"
]
