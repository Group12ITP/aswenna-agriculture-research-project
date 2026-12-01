"""
Optimizer Configuration and Global Parameters (agent/optimizer/config.py)
========================================================================
Centralized configuration values, exchange rate anchors, data recency guards,
and baseline specifications for the Aswenna Cost-Optimization Engine.
"""

from typing import List, Tuple
from agent.optimizer.residuals import (
    CALIBRATION_LOG_RESIDUALS_TIER_A,
    CALIBRATION_LOG_RESIDUALS_TIER_B
)

# =============================================================================
# MACROECONOMIC & EXCHANGE RATE ANCHORS
# =============================================================================

# Configured USD/LKR exchange rate anchor used throughout the Aswenna Cost Models.
# Source: Central Bank of Sri Lanka (CBSL) 2025/2026 indicative middle exchange rate
# anchor for agricultural macroeconomic budgeting and input price normalization.
DEFAULT_USD_LKR_RATE: float = 300.73

# Reference year for forward cost projections
CURRENT_YEAR: int = 2026

# Final survey/training year included in Department of Agriculture SEPC dataset
MODEL_TRAINING_END_YEAR: int = 2025


# =============================================================================
# TIER B PRICE RECENCY GUARD
# =============================================================================

# Minimum acceptable survey year for Tier B historical farm-gate prices.
# Any crop/district group whose most recent survey observation is prior to this year
# is flagged with `price_year_stale = True` and its gross margin is marked "not computable".
# Rationale: Nominal farm-gate prices prior to the 2022/2023 economic crisis and currency
# devaluation (when USD/LKR shifted from ~200 to >300) severely underestimate nominal
# revenues, rendering unadjusted historical prices economically incomparable to 2026 costs.
TIER_B_MIN_RECENCY_YEAR: int = 2023


# =============================================================================
# HISTORICAL SEASONAL PRICE BASELINE (TIER A)
# =============================================================================

# 4-year window for computing the multi-year seasonal retail price baseline
# (seasonal_mean_4yr) for Tier A crops when target harvest falls beyond 12 weeks.
# Covers the 4 most recent complete post-reform survey years (2022-2025).
# Source: Central Bank of Sri Lanka Weekly Retail Price Bulletins.
SEASONAL_BASELINE_YEARS: List[int] = [2022, 2023, 2024, 2025]


# =============================================================================
# MONTE CARLO & SAMPLING PARAMETERS
# =============================================================================

# Default number of iterations for Monte Carlo gross margin distribution simulation
DEFAULT_N_SIMULATIONS: int = 5000

# Fixed default random seed for deterministic simulation reproducibility
DEFAULT_SEED: int = 42

# Minimum sample threshold for empirical group bootstrapping.
# If a (crop, district, season) group has fewer than this many paired rows,
# it falls back to pooling across seasons for the same (crop, district).
FALLBACK_MIN_SAMPLE_SIZE: int = 5

# Sample size threshold for low-sample warnings
LOW_SAMPLE_THRESHOLD: int = 8
LOW_SAMPLE_FARM_SHARE_THRESHOLD: int = 10


# =============================================================================
# OUTPUT POLICY & CONSERVATIVE DISPLAY GUARDS
# =============================================================================

# Default conservative display policy for Tier B field crops and grains.
# When False: Tier B scenarios return margin_status = "cost_only", reporting predicted
# economic cost, cash cost, break-even price, latest observed farm-gate price and year,
# and flags, but suppressing margin percentiles (P10/P50/P90) and excluding them from profit ranking.
PROFIT_DISPLAY_TIER_B: bool = False

# Tier A Profit Display Policy: "reference_only" (default) or "scenario"
# In "reference_only" mode, simulated margin percentiles (P10/P50/P90), loss probability,
# and stress margin P50 are withheld from assistant-facing output; smallholders receive
# cost range, typical cost estimate, adjusted break-even, latest observed price, and reference_margin_* fields.
# In "scenario" mode, full simulation output is returned alongside a mandatory validation note.
PROFIT_DISPLAY_TIER_A: str = "reference_only"

# Mandatory validation note displayed on Tier A scenarios when PROFIT_DISPLAY_TIER_A == "scenario"
TIER_A_SCENARIO_VALIDATION_NOTE: str = (
    "Backtest (2023-2025, N=39): predicted loss probability 47.7% vs realized 5.1%; "
    "margin error worse than simple baselines; use for illustration only."
)

# Tightened recency guard: minimum number of survey observations required from
# TIER_B_MIN_RECENCY_YEAR (2023) or later in the price window. If fewer than this number,
# the scenario is flagged with `price_year_stale = True` and margin is marked "not computable".
TIER_B_MIN_RECENT_COUNT: int = 2

# Stale-Price and Stale-Cost Recency Guards
# When latest_observed_price_year < LATEST_PRICE_STALE_THRESHOLD_YEAR (2023),
# `latest_price_year_stale = True`, `break_even_gap_lkr_kg = None`, and `break_even_gap_explanation`
# reports that the latest survey price is from <year> and is too old to compare.
LATEST_PRICE_STALE_THRESHOLD_YEAR: int = 2023

# When cost_reference_year < COST_REFERENCE_STALE_THRESHOLD_YEAR (2022),
# `cost_reference_year_stale = True`, `cost_ratio_to_reference = None`, and `cost_ratio_explanation`
# reports that the latest survey cost is from <year> and is too old to compare.
COST_REFERENCE_STALE_THRESHOLD_YEAR: int = 2022

# Minimum denominator threshold in LKR for calculating percentage differences;
# when absolute denominator is below this threshold, percentage difference is skipped.
MIN_DENOMINATOR_FOR_PERCENTAGE: float = 20000.0

# Minimum historical survey sample count required to qualify for reference margin ranking.
# Scenarios with reference_margin_n < REFERENCE_MARGIN_MIN_SAMPLE_SIZE are flagged with
# `reference_margin_low_sample = True` and placed into `not_rankable` with reason "low reference sample".
REFERENCE_MARGIN_MIN_SAMPLE_SIZE: int = 3


# =============================================================================
# RECALIBRATED CONFORMAL COST INTERVALS (80% LEVEL)
# =============================================================================

# Calibrated on rolling-origin backtests (train on < T, test on T for T=2019-2024).
# Replaces fixed log-residual sigma with empirical residual quantiles q10 and q90 of ln(realized / predicted).
# Multipliers applied to predicted cost: (lower_multiplier, upper_multiplier)
# Window 1: Expanding baseline from 2019 [2019, T-1] (DEFAULT)
COST_CONFORMAL_INTERVAL_TIER_A: tuple = (0.923, 1.799)  # q10 = -0.0797, q90 = +0.5874, width = 0.876x
COST_CONFORMAL_INTERVAL_TIER_B: tuple = (0.996, 1.798)  # q10 = -0.0038, q90 = +0.5867, width = 0.802x
COST_CONFORMAL_INTERVAL_POOLED: tuple = (0.972, 1.799)  # q10 = -0.0281, q90 = +0.5870, width = 0.827x

# Window 2: Rolling 3-year window [T-3, T-1] (optional recent-window calibration)
COST_CONFORMAL_INTERVAL_TIER_A_RECENT_3YR: tuple = (0.870, 1.686)  # q10 = -0.1389, q90 = +0.5221, width = 0.816x
COST_CONFORMAL_INTERVAL_TIER_B_RECENT_3YR: tuple = (0.992, 1.804)  # q10 = -0.0076, q90 = +0.5902, width = 0.812x
COST_CONFORMAL_INTERVAL_POOLED_RECENT_3YR: tuple = (0.966, 1.785)  # q10 = -0.0348, q90 = +0.5797, width = 0.819x

# Config option: whether to use rolling 3-year recent window instead of expanding baseline
USE_RECENT_WINDOW_CALIBRATION: bool = False

# Measured median predicted/realized cost ratio per tier from out-of-sample live-aligned models (deep_audit_rows.csv)
# 2023-2025 Pooled Median Bias: Tier A = 0.939 (N=39), Tier B = 0.864 (N=156), Pooled = 0.881 (N=195)
COST_BIAS_NOTE_TIER_A: float = 0.939
COST_BIAS_NOTE_TIER_B: float = 0.864
COST_BIAS_NOTE_POOLED: float = 0.881

# Recent Cost Bias Figures computed strictly from the live-aligned 2024-2025 out-of-sample median predicted/realized cost ratio per tier
# 2024-2025 Median Pred/Realized: Tier A = 0.8833 (N=23), Tier B = 0.8733 (N=94), Pooled = 0.8752 (N=117)
# Definitions:
#   typical_cost_underestimate_pct = (1.0 - median(predicted/realized)) * 100
#   realized_cost_higher_than_predicted_pct = ((1.0 / median(predicted/realized)) - 1.0) * 100
TYPICAL_COST_UNDERESTIMATE_PCT_TIER_A: float = 11.7
TYPICAL_COST_UNDERESTIMATE_N_TIER_A: int = 23
REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_A: float = 13.2
REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_A: int = 23
REALIZED_COST_NOTE_TIER_A: str = "In 2024-2025 surveys, actual costs were typically 13.2% higher than predicted (N=23)."

TYPICAL_COST_UNDERESTIMATE_PCT_TIER_B: float = 12.7
TYPICAL_COST_UNDERESTIMATE_N_TIER_B: int = 94
REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_TIER_B: float = 14.5
REALIZED_COST_HIGHER_THAN_PREDICTED_N_TIER_B: int = 94
REALIZED_COST_NOTE_TIER_B: str = "In 2024-2025 surveys, actual costs were typically 14.5% higher than predicted (N=94)."

TYPICAL_COST_UNDERESTIMATE_PCT_POOLED: float = 12.5
TYPICAL_COST_UNDERESTIMATE_N_POOLED: int = 117
REALIZED_COST_HIGHER_THAN_PREDICTED_PCT_POOLED: float = 14.3
REALIZED_COST_HIGHER_THAN_PREDICTED_N_POOLED: int = 117
REALIZED_COST_NOTE_POOLED: str = "In 2024-2025 surveys, actual costs were typically 14.3% higher than predicted (N=117)."

# Typical Cost Estimate Multipliers: 1 / median(pred/realized) from live-aligned 2024-2025 residuals
# Used strictly for display: typical_cost_estimate_lkr = predicted_cost * multiplier
TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_A: float = 1.1321  # 1 / 0.8833, N=23 (13.2% higher)
TYPICAL_COST_ESTIMATE_MULTIPLIER_TIER_B: float = 1.1450  # 1 / 0.8733, N=94 (14.5% higher)
TYPICAL_COST_ESTIMATE_MULTIPLIER_POOLED: float = 1.1426  # 1 / 0.8752, N=117 (14.3% higher)

# Farmer-facing cost reading note explaining model prediction vs actual survey spending
COST_READING_NOTE_TIER_A: str = (
    "The model estimate is usually close to the lower end of what farms actually spent "
    "(in the 2024-2025 surveys, realized cost was typically 13.2% higher, N=23)."
)
COST_READING_NOTE_TIER_B: str = (
    "The model estimate is usually close to the lower end of what farms actually spent "
    "(in the 2024-2025 surveys, realized cost was typically 14.5% higher, N=94)."
)
COST_READING_NOTE_POOLED: str = (
    "The model estimate is usually close to the lower end of what farms actually spent "
    "(in the 2024-2025 surveys, realized cost was typically 14.3% higher, N=117)."
)

# Cost draw centre note documenting the median residual used by empirical Monte Carlo draws
COST_DRAW_CENTRE_NOTE_TIER_A: str = (
    "Monte Carlo cost draws are bootstrapped from 2019-2024 calibration log residuals "
    "(median +8.3%, N=57), which is centred below the recent 2024-2025 survey spending median (+13.2%, N=23)."
)
COST_DRAW_CENTRE_NOTE_TIER_B: str = (
    "Monte Carlo cost draws are bootstrapped from 2019-2024 calibration log residuals "
    "(median +24.1%, N=226), which is centred above the recent 2024-2025 survey spending median (+14.5%, N=94)."
)

# Monte Carlo cost draw method: "empirical_residual" (default) or "lognormal" (legacy)
# In empirical_residual mode, draw cost = predicted * exp(r), where r is bootstrapped
# from the live-aligned log residuals of the same tier (expanding window 2019-2024, fixed seed),
# so that the true center, variance, and skew of the observed errors are preserved.
COST_DRAW_METHOD: str = "empirical_residual"

# Deterministic Interval Coverage Notes built strictly from stored backtest results
# Lists only per-year coverages that used earlier years only (2023, 2024, 2025 with N per year).
# Pooled 2023-2025 coverage is labeled explicitly as partly in-sample.
INTERVAL_COVERAGE_NOTE_TIER_A: str = (
    "Empirical 80% conformal cost interval coverage varied by year across out-of-sample backtests calibrated strictly on earlier years: "
    "50.0% in 2023 (N=16), 100.0% in 2024 (N=16), and 100.0% in 2025 (N=7). "
    "Pooled 2023-2025 coverage (84.6%, N=39) is partly in-sample. "
    "The prediction band is wide ([0.923x to 1.799x of predicted cost]), and coverage varied by year across evaluated seasons."
)

INTERVAL_COVERAGE_NOTE_TIER_B: str = (
    "Empirical 80% conformal cost interval coverage varied by year across out-of-sample backtests calibrated strictly on earlier years: "
    "69.4% in 2023 (N=62), 92.2% in 2024 (N=64), and 93.3% in 2025 (N=30). "
    "Pooled 2023-2025 coverage (85.9%, N=156) is partly in-sample. "
    "The prediction band is wide ([0.996x to 1.798x of predicted cost]), and coverage varied by year across evaluated seasons."
)

INTERVAL_COVERAGE_NOTE_POOLED: str = (
    "Empirical 80% conformal cost interval coverage varied by year across out-of-sample backtests calibrated strictly on earlier years: "
    "65.4% in 2023 (N=78), 92.5% in 2024 (N=80), and 94.6% in 2025 (N=37). "
    "Pooled 2023-2025 coverage (85.6%, N=195) is partly in-sample. "
    "The prediction band is wide ([0.923x-1.799x] for Tier A, [0.996x-1.798x] for Tier B), and coverage varied by year across evaluated seasons."
)

# Config option: whether to apply multiplicative cost bias correction (C_corrected = C / cost_bias_note)
# Default is False (uses unadjusted predicted cost from the validated ExtraTrees regression model).
APPLY_COST_BIAS_CORRECTION: bool = False

# Whether to use empirical conformal cost intervals (80% level) instead of fixed sigma
USE_CONFORMAL_COST_INTERVALS: bool = True

# Model ranking validation flag & caveat
RANKING_VALIDATED: bool = False
RANKING_VALIDATED_REASON: str = "Within-district rank correlation was not distinguishable from the historical baseline in the backtest (rho = 0.24 vs 0.25, delta 95% CI: [-0.25, +0.21])."

# Recent farm share statistics from survey rows from 2024 onwards (>= 2024) in joined_cost_price.csv
TIER_A_FARM_SHARE_RECENT: dict = {
    "Bitter Gourd": {"n": 0, "median_share_pct": None, "low_evidence": True},
    "Brinjal": {"n": 3, "median_share_pct": 46.28, "low_evidence": False},
    "Cabbage": {"n": 3, "median_share_pct": 23.86, "low_evidence": False},
    "Capsicum": {"n": 1, "median_share_pct": 59.26, "low_evidence": True},
    "Carrot": {"n": 3, "median_share_pct": 35.59, "low_evidence": False},
    "Green Chilli": {"n": 3, "median_share_pct": 35.35, "low_evidence": False},
    "Pole Bean": {"n": 4, "median_share_pct": 49.97, "low_evidence": False},
    "Pumpkin": {"n": 1, "median_share_pct": 40.51, "low_evidence": True},
    "Tomato": {"n": 5, "median_share_pct": 54.25, "low_evidence": False},
}

# Measured price ratio statistics and caveats per Tier A crop from Part A decomposition
TIER_A_BACKTEST_CAVEATS: dict = {
    "Brinjal": {
        "crop": "Brinjal",
        "n_held_out_observations": 5,
        "low_evidence": False,
        "total_price_ratio": 0.582,
        "retail_level_error": 0.604,
        "farm_share_error": 0.930,
        "sampled_farm_share_median_pct": 48.7,
        "realized_farm_share_mean_pct": 56.5,
        "direction": "underestimate (-41.8%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.346 (2023) to 1.060 (2025) as retail moving averages caught up to market inflation.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 58.2% of realized produce price (retail error: 0.604, farm-share error: 0.930)."
    },
    "Cabbage": {
        "crop": "Cabbage",
        "n_held_out_observations": 5,
        "low_evidence": False,
        "total_price_ratio": 0.722,
        "retail_level_error": 0.651,
        "farm_share_error": 1.113,
        "sampled_farm_share_median_pct": 28.1,
        "realized_farm_share_mean_pct": 28.8,
        "direction": "underestimate (-27.8%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.707 (2023) to 1.036 (2025) as retail moving averages reached parity.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 72.2% of realized produce price (retail error: 0.651, farm-share error: 1.113)."
    },
    "Capsicum": {
        "crop": "Capsicum",
        "n_held_out_observations": 2,
        "low_evidence": True,
        "total_price_ratio": 0.427,
        "retail_level_error": 0.580,
        "farm_share_error": 0.746,
        "sampled_farm_share_median_pct": 49.9,
        "realized_farm_share_mean_pct": 67.8,
        "direction": "underestimate (-57.3%)",
        "bias_trend_2023_to_2025": "Total price ratio was 0.430 (2023) and 0.425 (2024); no survey rows observed in 2025.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 42.7% of realized produce price (retail error: 0.580, farm-share error: 0.746) [LOW EVIDENCE: only 2 held-out survey rows in 2023-2025]."
    },
    "Carrot": {
        "crop": "Carrot",
        "n_held_out_observations": 5,
        "low_evidence": False,
        "total_price_ratio": 0.785,
        "retail_level_error": 0.675,
        "farm_share_error": 1.184,
        "sampled_farm_share_median_pct": 49.8,
        "realized_farm_share_mean_pct": 46.1,
        "direction": "underestimate (-21.5%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.589 (2023) to 1.065 (2025) as retail moving averages rose.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 78.5% of realized produce price (retail error: 0.675, farm-share error: 1.184)."
    },
    "Green Chilli": {
        "crop": "Green Chilli",
        "n_held_out_observations": 5,
        "low_evidence": False,
        "total_price_ratio": 0.805,
        "retail_level_error": 0.727,
        "farm_share_error": 1.086,
        "sampled_farm_share_median_pct": 48.3,
        "realized_farm_share_mean_pct": 54.1,
        "direction": "underestimate (-19.5%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.491 (2023) to 1.275 (2025) as retail moving averages caught up.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 80.5% of realized produce price (retail error: 0.727, farm-share error: 1.086)."
    },
    "Pole Bean": {
        "crop": "Pole Bean",
        "n_held_out_observations": 7,
        "low_evidence": False,
        "total_price_ratio": 0.656,
        "retail_level_error": 0.592,
        "farm_share_error": 1.105,
        "sampled_farm_share_median_pct": 52.1,
        "realized_farm_share_mean_pct": 47.7,
        "direction": "underestimate (-34.4%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.569 (2023) to 0.831 (2025).",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 65.6% of realized produce price (retail error: 0.592, farm-share error: 1.105)."
    },
    "Pumpkin": {
        "crop": "Pumpkin",
        "n_held_out_observations": 2,
        "low_evidence": True,
        "total_price_ratio": 0.335,
        "retail_level_error": 0.749,
        "farm_share_error": 0.453,
        "sampled_farm_share_median_pct": 19.7,
        "realized_farm_share_mean_pct": 44.0,
        "direction": "underestimate (-66.5%)",
        "bias_trend_2023_to_2025": "Total price ratio rose from 0.296 (2023) to 0.374 (2024); no survey rows observed in 2025.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 33.5% of realized produce price (retail error: 0.749, farm-share error: 0.453) [LOW EVIDENCE: only 2 held-out survey rows in 2023-2025]."
    },
    "Tomato": {
        "crop": "Tomato",
        "n_held_out_observations": 8,
        "low_evidence": False,
        "total_price_ratio": 0.756,
        "retail_level_error": 0.677,
        "farm_share_error": 1.077,
        "sampled_farm_share_median_pct": 41.1,
        "realized_farm_share_mean_pct": 46.8,
        "direction": "underestimate (-24.4%)",
        "bias_trend_2023_to_2025": "Total price ratio expanded from 0.470 (2023) to 1.513 (2025) as retail moving averages reached parity.",
        "caveat": "In 2023-2025 temporal backtesting, optimizer farm-gate price averaged 75.6% of realized produce price (retail error: 0.677, farm-share error: 1.077)."
    },
    "Bitter Gourd": {
        "crop": "Bitter Gourd",
        "n_held_out_observations": 0,
        "low_evidence": True,
        "total_price_ratio": None,
        "retail_level_error": None,
        "farm_share_error": None,
        "sampled_farm_share_median_pct": 61.35,
        "realized_farm_share_mean_pct": None,
        "direction": "unobserved in 2023-2025 surveys",
        "bias_trend_2023_to_2025": "No field survey rows were conducted for Bitter Gourd in 2023-2025 held-out years.",
        "caveat": "No field survey rows were conducted for Bitter Gourd in 2023-2025 held-out years; backtest price error decomposition unobserved [LOW EVIDENCE: 0 held-out survey rows in 2023-2025]."
    }
}



