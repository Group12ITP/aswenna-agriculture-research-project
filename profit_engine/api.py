#!/usr/bin/env python3
"""
Unified Farmer Profit Advisory & Multi-Engine API (profit_engine/api.py)
========================================================================
Comprehensive API serving:
1. Combined Farmer Profit Calculator (Joined Cost + Price + Logistics + Leafy)
2. Standalone Cultivation Cost Estimator (All 23 crops in DOA ExtraTrees Champion Regressor)
3. Standalone Vegetable Price Forecaster (All 32 commodities in CBSL Forecasting Suite)
4. Logistics & Dedicated Economic Centres Directory

Strictly read-only on 'COC folder' and 'Price folder'.
"""

import sys
import os
import math
import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any, List

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from profit_engine.assistant_api import router as assistant_router
from profit_engine.speech_api import router as speech_router
from profit_engine.tts_api import router as tts_router
from profit_engine.map_links import router as map_link_router

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("profit_engine.api")

# Workspace Paths
BASE_DIR = Path(__file__).resolve().parent.parent
COC_DIR = BASE_DIR / "COC folder"
PRICE_DIR = BASE_DIR / "Price folder" / "veg_price_forecasting"
PROFIT_DIR = BASE_DIR / "profit_engine"

for p in [str(COC_DIR), str(PRICE_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Mappings between COC crops and Price Forecaster catalog
COC_TO_FORECASTER_MAP = {
    'Tomato': 'Tomato No1.',
    'Carrot': 'Carrot',
    'Brinjal': 'Brinjal',
    'Green Chilli': 'Green Chillies',
    'Capsicum': 'Cap Chillies',
    'Bitter Gourd': 'Bitter Gourd',
    'Pumpkin': 'Red Pumpkin',
    'Cabbage': 'Cabbage Seed',
    'Beetroot': 'Beet Root',
    'Pole Bean': 'Beans Green',
    'Potato': 'Potatoes Nuwara Eliya',
    'Manioc': 'Manioc'
}

# Canonical Verified Agronomic Districts for all 23 Crops (Department of Agriculture Records)
CROP_DISTRICTS_MAP = {
    'Big Onion': ['Matale'],
    'Bitter Gourd': ['Hambantota'],
    'Black Gram': ['Anuradhapura', 'Mahaweli System H', 'Vavuniya'],
    'Brinjal': ['Anuradhapura', 'Hambantota'],
    'Cabbage': ['Nuwara Eliya'],
    'Capsicum': ['Badulla'],
    'Carrot': ['Nuwara Eliya'],
    'Cowpea': ['Ampara', 'Monaragala'],
    'Gingelly': ['Anuradhapura', 'Hambantota'],
    'Green Chilli': ['Anuradhapura'],
    'Green Gram': ['Hambantota'],
    'Groundnut': ['Monaragala'],
    'Kurakkan': ['Anuradhapura'],
    'Maize': ['Ampara', 'Ampara (West)', 'Anuradhapura', 'Badulla', 'Mahaweli System H', 'Monaragala'],
    'Manioc': ['Gampaha'],
    'Paddy': ['Ampara', 'Ampara (East)', 'Ampara (West)', 'Anuradhapura', 'Batticaloa', 'Gampaha', 'Hambantota', 'Kalutara', 'Kandy', 'Kurunegala', 'Mahaweli System B', 'Mahaweli System C', 'Mahaweli System H', 'Mannar', 'Polonnaruwa', 'Trincomalee', 'Udawalawa', 'Whole Island'],
    'Pole Bean': ['Badulla', 'Matale'],
    'Potato': ['Badulla', 'Nuwara Eliya'],
    'Pumpkin': ['Anuradhapura'],
    'Red Onion': ['Jaffna', 'Puttalam', 'Trincomalee'],
    'Soybean': ['Mahaweli System H'],
    'Sweet Potato': ['Matale'],
    'Tomato': ['Badulla', 'Kandy']
}

# Global Service Handles
forecaster_service = None
predict_with_interval_fn = None
cost_model_version = "extratrees_champion_v2"
joined_df = None
coc_model_ready_df = None
vehicles_df = None
economic_centres_df = None
distances_df = None
prices_long_df = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global forecaster_service, predict_with_interval_fn, cost_model_version
    global joined_df, coc_model_ready_df, vehicles_df, economic_centres_df, distances_df, prices_long_df

    logger.info("Initializing Unified Farmer Advisory API with Multi-Engine Support...")

    # 1. Load Cost Model
    try:
        from predict_with_intervals import predict_with_interval, MODEL_VERSION
        predict_with_interval_fn = predict_with_interval
        cost_model_version = MODEL_VERSION
        logger.info(f"Cultivation Cost ML model ({MODEL_VERSION}) successfully loaded.")
    except Exception as e:
        logger.error(f"Failed to load Cost model: {e}", exc_info=True)

    # 2. Load Price Forecaster
    current_cwd = os.getcwd()
    try:
        os.chdir(PRICE_DIR)
        from backend.inference import get_service
        forecaster_service = get_service()
        logger.info("Vegetable Price Forecaster service successfully loaded.")
    except Exception as e:
        logger.error(f"Failed to load Price forecaster: {e}", exc_info=True)
    finally:
        os.chdir(current_cwd)

    # 3. Load Datasets
    joined_df = pd.read_csv(PROFIT_DIR / "joined_cost_price.csv")
    coc_model_ready_df = pd.read_csv(COC_DIR / "data" / "processed" / "coc_model_ready.csv")
    
    vehicles_df = pd.read_csv(PROFIT_DIR / "vehicles.csv")
    vehicles_df['vehicle_name'] = vehicles_df['vehicle_name'].astype(str)
    vehicles_df['fuel_type'] = vehicles_df['fuel_type'].astype(str)
    
    economic_centres_df = pd.read_csv(PROFIT_DIR / "economic_centres.csv")
    economic_centres_df['economic_centre_name'] = economic_centres_df['economic_centre_name'].astype(str)
    
    distances_df = pd.read_csv(PROFIT_DIR / "district_distances.csv")
    distances_df['farm_district'] = distances_df['farm_district'].astype(str)
    distances_df['target_economic_centre'] = distances_df['target_economic_centre'].astype(str)

    prices_long_df = pd.read_csv(BASE_DIR / "Price folder" / "etl" / "_output" / "master_prices_long.csv")

    logger.info("Unified Advisory API initialized and ready.")
    try:
        yield
    finally:
        from profit_engine.research_api import worker
        worker.stop()
        from profit_engine.aswanna_api import services as aswanna_services
        aswanna_services.stop()
        logger.info("Shutting down Unified Advisory API...")

app = FastAPI(
    title="Aswenna - Agricultural Decision Support System API",
    description="Multi-engine API combining Cultivation Cost Predictor, Price Forecaster, and Farmer Profit Advisory",
    version="2.1.0",
    lifespan=lifespan
)

app.include_router(assistant_router)
from profit_engine.doa_api import router as doa_router
app.include_router(doa_router)
app.include_router(speech_router)
app.include_router(tts_router)
app.include_router(map_link_router)
from profit_engine.research_api import router as research_router
app.include_router(research_router)
from profit_engine.aswanna_api import router as aswanna_router
app.include_router(aswanna_router)
from profit_engine.call_followup_api import router as call_followup_router
app.include_router(call_followup_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------------------------------------------------
# Request Schemas
# -----------------------------------------------------------------------------

class AdvisoryRequest(BaseModel):
    crop: str = Field("Tomato", description="Crop variety")
    district: str = Field("Badulla", description="Agrarian district of farm")
    season: str = Field("Maha", description="Cultivation season: Maha or Yala")
    year_start: int = Field(2025, description="Cultivation start year")
    usd_lkr_rate: float = Field(310.0, description="USD/LKR exchange rate")
    irrigation_type: str = Field("Irrigated", description="Water regime")
    forecast_horizon_weeks: int = Field(4, description="Harvest price forecast horizon in weeks (1, 4, 8, 12)")
    acreage: float = Field(1.0, description="Farm size in acres")
    vehicle_id: str = Field("dimo_batta_ht2", description="Vehicle ID for harvest transport")
    target_economic_centre: Optional[str] = Field("Keppetipola Economic Centre", description="Selected trading market")
    custom_yield_kg: Optional[float] = Field(None, description="Custom yield per acre override")
    custom_market_price: Optional[float] = Field(None, gt=0, allow_inf_nan=False, description="Quoted selling price at the selected economic centre (LKR/kg)")
    custom_buyer_price: Optional[float] = Field(None, ge=0, allow_inf_nan=False, description="Custom collector offer at farm-gate (Rs/kg)")
    diesel_price: float = Field(315.0, description="Diesel pump price (Rs/L)")
    petrol_price: float = Field(360.0, description="Petrol pump price (Rs/L)")
    post_harvest_loss_pct: float = Field(8.0, description="Sorting loss percentage")
    enable_leafy: bool = Field(True, description="Cultivate border leafy greens")
    leafy_crop: str = Field("Gotukola", description="Leafy green variety")
    leafy_perches: float = Field(5.0, description="Area in perches for leafy greens")

class CostEstimateRequest(BaseModel):
    crop: str = Field("Tomato", description="Any of the 23 supported crops")
    district: str = Field("Badulla", description="District")
    season: str = Field("Maha", description="Maha or Yala")
    irrigation_type: str = Field("Irrigated", description="Irrigated, Rainfed, or Unspecified")
    year_start: int = Field(2025, ge=2014, le=2030, description="Year")
    usd_lkr_rate: float = Field(310.0, ge=50, le=1000, allow_inf_nan=False, description="USD exchange rate")
    acreage: float = Field(1.0, gt=0, le=10000, allow_inf_nan=False, description="Acreage")
    custom_yield_kg: Optional[float] = Field(None, gt=0, allow_inf_nan=False, description="Custom expected yield per acre override")

class HarvestSalesRequest(CostEstimateRequest):
    harvest_start: date | None = None
    harvest_end: date | None = None


from profit_engine.cost_engine import apply_yield_and_scale_adjustment


def get_crop_cost_profile(crop):
    from profit_engine.cost_engine import get_crop_cost_profile as shared_profile
    return shared_profile(coc_model_ready_df, crop)



def resolve_cost_prediction(cost_input):
    """Run shared inference; never present fabricated ranges as model intervals."""
    profile = get_crop_cost_profile(cost_input['Crop'])
    try:
        prediction = predict_with_interval_fn(cost_input, confidence=0.80)
        values = [float(prediction.predicted_cost), float(prediction.interval_low), float(prediction.interval_high)]
        if not all(math.isfinite(v) and v > 0 for v in values) or not values[1] <= values[0] <= values[2]:
            raise ValueError("Invalid model cost or interval")
    except Exception as exc:
        logger.exception("Cost model inference failed")
        raise HTTPException(status_code=503, detail="Cost prediction is unavailable. Please retry later.") from exc
    return prediction, profile


def validate_cost_survey_combination(crop, district, season, irrigation_type):
    from profit_engine.cost_engine import validate_cost_survey_combination as shared_coverage
    return shared_coverage(coc_model_ready_df, crop, district, season, irrigation_type)



# -----------------------------------------------------------------------------
# Metadata & System Health
# -----------------------------------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "brand": "Aswenna (අස්වැන්න)",
        "cost_model_loaded": predict_with_interval_fn is not None,
        "cost_model_version": cost_model_version,
        "cost_model_algorithm": "ExtraTreesRegressor (Champion, LOSO MAE Rs 22,822 | R2 0.9329)",
        "price_forecaster_loaded": forecaster_service is not None,
        "cost_crops_count": len(coc_model_ready_df['Crop'].unique()) if coc_model_ready_df is not None else 23,
        "price_vegetables_count": len(forecaster_service.get_vegetables()) if forecaster_service is not None else 32,
        "combined_pilot_crops_count": len(COC_TO_FORECASTER_MAP),
        "api_version": "2.2.0"
    }

@app.get("/api/metadata")
def get_metadata():
    combined_crops = sorted(list(COC_TO_FORECASTER_MAP.keys()))
    all_cost_crops = sorted(coc_model_ready_df['Crop'].dropna().unique().tolist()) if coc_model_ready_df is not None else combined_crops
    all_price_commodities = [v['name'] for v in forecaster_service.get_vegetables()] if forecaster_service is not None else []
    districts = sorted(coc_model_ready_df['District'].dropna().unique().tolist()) if coc_model_ready_df is not None else []
    vehicles = vehicles_df.to_dict(orient="records") if vehicles_df is not None else []
    economic_centres = economic_centres_df.to_dict(orient="records") if economic_centres_df is not None else []
    leafy_crops = sorted(prices_long_df[prices_long_df['category'] == 'leafy vegetables']['product_name'].unique().tolist()) if prices_long_df is not None else []

    return {
        "combined_crops": combined_crops,
        "all_cost_crops": all_cost_crops,
        "cost_model_version": cost_model_version,
        "cost_model_algorithm": "ExtraTreesRegressor (Champion, LOSO MAE Rs 22,822 | R2 0.9329)",
        "all_price_commodities": all_price_commodities,
        "districts": districts,
        "seasons": ["Maha", "Yala"],
        "irrigation_types": ["Irrigated", "Rainfed", "Unspecified"],
        "forecast_horizons": [1, 4, 8, 12],
        "vehicles": vehicles,
        "economic_centres": economic_centres,
        "leafy_crops": leafy_crops,
        "crop_districts_map": {crop: sorted(rows["District"].dropna().unique().tolist()) for crop, rows in coc_model_ready_df.groupby("Crop")} if coc_model_ready_df is not None else {},
        "crop_cost_profiles": {crop: get_crop_cost_profile(crop) for crop in sorted(coc_model_ready_df["Crop"].dropna().unique())} if coc_model_ready_df is not None else {},
        "fuel_defaults": {
            "Diesel": 315.0,
            "Petrol": 360.0
        }
    }

# -----------------------------------------------------------------------------
# Module 1: Dedicated Cultivation Cost Engine (All 23 Crops)
# -----------------------------------------------------------------------------

@app.post("/api/cost/predict")
def predict_cultivation_cost_only(req: CostEstimateRequest):
    from profit_engine.cost_engine import predict_with_runtime
    return predict_with_runtime(req, coc_model_ready_df, predict_with_interval_fn)

# -----------------------------------------------------------------------------
# Module 2: Dedicated Vegetable Price Forecaster (All 32 Commodities)
# -----------------------------------------------------------------------------

class BenchmarkRequest(BaseModel):
    crop: str
    district: str
    season: str
    irrigation_type: str
    reported_cost: float = Field(..., gt=0, allow_inf_nan=False, description="Full economic cultivation cost, LKR/acre")
    area_acres: float = Field(1, ge=0.25, le=10, allow_inf_nan=False)
    reference_year: int = Field(2026, ge=2014, le=2030)
    usd_lkr_rate: float = Field(300.73, ge=50, le=1000, allow_inf_nan=False)


def run_cost_benchmark(arguments):
    from agent.optimizer.benchmark import benchmark_cost
    return benchmark_cost(**arguments)


@app.post("/api/optimizer/benchmark")
def benchmark_reported_cost(req: BenchmarkRequest):
    if coc_model_ready_df is None:
        raise HTTPException(status_code=503, detail="Cost survey data is not loaded.")
    validate_cost_survey_combination(req.crop, req.district, req.season, req.irrigation_type)
    try:
        result = run_cost_benchmark(req.model_dump())
    except Exception as exc:
        logger.exception("Optimizer benchmark failed")
        raise HTTPException(status_code=503, detail="Cost benchmark is unavailable.") from exc
    if result.get('status') != 'success':
        raise HTTPException(status_code=503, detail="Cost benchmark is unavailable.")
    return result

@app.get("/api/price/vegetables")
def get_all_price_vegetables():
    if forecaster_service is None:
        raise HTTPException(status_code=503, detail="Price forecasting service not loaded.")
    return forecaster_service.get_vegetables()

@app.get("/api/price/forecast")
def get_single_price_forecast(
    vegetable: str = Query("Tomato No1.", description="Any of the 32 vegetables"),
    horizon: int = Query(4, description="Horizon in weeks (1, 4, 8, 12)"),
    model: str = Query("selected", description="Model option: selected, naive, seasonal_mean_4yr")
):
    if forecaster_service is None:
        raise HTTPException(status_code=503, detail="Price forecasting service not loaded.")

    try:
        fc = forecaster_service.get_forecast(vegetable=vegetable, horizon=horizon, model=model)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Forecast error: {e}")

    try:
        hist = forecaster_service.get_history(vegetable=vegetable, weeks=52)
    except Exception:
        hist = []

    return {
        "forecast": fc,
        "history": hist
    }

# -----------------------------------------------------------------------------
# Farm Journey: Harvest sales estimates
# -----------------------------------------------------------------------------

def harvest_retail_forecast(crop, start, end, today):
    commodity = COC_TO_FORECASTER_MAP.get(crop, crop)
    if forecaster_service is None or not any(
        item['name'] == commodity and item['unit'].strip().lower() in {'kg', '1kg', '1 kg'}
        for item in forecaster_service.get_vegetables()
    ):
        return None

    forecasts = []
    for horizon in (1, 4, 8, 12):
        try:
            record = forecaster_service.get_forecast(vegetable=commodity, horizon=horizon)
            target = date.fromisoformat(record['target_date'])
            price = float(record['point_forecast'])
            if math.isfinite(price) and price > 0:
                forecasts.append((target, price, record))
        except (KeyError, TypeError, ValueError, RuntimeError):
            logger.warning("Harvest sales forecast unavailable for %s at %d weeks", commodity, horizon)
    if not forecasts:
        return None

    in_window = [row for row in forecasts if start and max(today, start) <= row[0] <= end]
    comparison_date = start + (end - start) // 2 if start else today
    target, price, record = min(in_window or forecasts, key=lambda row: abs(row[0] - comparison_date))
    return dict(commodity=commodity, price_lkr_kg=price, target_date=target.isoformat(),
                origin_date=record.get('origin_date'), model=record.get('model_used'),
                matches_harvest_window=bool(in_window), stale=target < today)


def historical_harvest_price(req, survey):
    prices = survey.loc[
        (survey['Crop'] == req.crop) & (survey['District'] == req.district)
        & (survey['Season'] == req.season) & (survey['Irrigation_Type'] == req.irrigation_type)
        & (survey['Year_Start'] < req.year_start), ['Year_Start', 'Price_of_Produce']]
    prices = prices[np.isfinite(prices['Price_of_Produce']) & (prices['Price_of_Produce'] > 0)]
    if prices.empty:
        return None
    year = int(prices['Year_Start'].max())
    price = float(prices.loc[prices['Year_Start'] == year, 'Price_of_Produce'].median())
    return dict(basis='historical_farm_gate', price_lkr_kg=price, reference_year=year)


@app.post("/api/journey/harvest-sales")
def predict_harvest_sales(req: HarvestSalesRequest):
    from agent.tools.profit_tool import compute_profit

    if req.harvest_start and req.harvest_end and req.harvest_start > req.harvest_end:
        raise HTTPException(status_code=422, detail="The harvest window dates are out of order.")
    cost = predict_cultivation_cost_only(req)
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    forecast = harvest_retail_forecast(req.crop, req.harvest_start or req.harvest_end,
                                      req.harvest_end or req.harvest_start, today)
    if forecast and forecast['matches_harvest_window']:
        sale_price = dict(basis='retail_proxy', price_lkr_kg=forecast['price_lkr_kg'])
    else:
        sale_price = historical_harvest_price(req, coc_model_ready_df)

    profit = None
    if sale_price:
        profit = compute_profit(cost['total_cost_incl_imputed'], sale_price['price_lkr_kg'],
                                cost['total_harvest_kg'])
    return {'cost': cost, 'forecast': forecast, 'sale_price': sale_price, 'profit': profit}


class FieldSimulationRequest(BaseModel):
    crop: str = Field(min_length=1, max_length=80)
    district: str = Field(min_length=1, max_length=80)
    season: str
    irrigation_type: str
    acreage: float = Field(gt=0, le=10000, allow_inf_nan=False)
    year_start: int = Field(ge=2014, le=2030)
    usd_lkr_rate: float = Field(310, ge=50, le=1000, allow_inf_nan=False)
    cash_budget_lkr: float | None = Field(None, gt=0, le=1e10, allow_inf_nan=False)


@app.post("/api/planning/field")
def field_simulation(req: FieldSimulationRequest):
    from agent.resource_planner import plan_resources

    validate_cost_survey_combination(req.crop, req.district, req.season, req.irrigation_type)
    plan = plan_resources({
        'crop': req.crop, 'district': req.district, 'season': req.season,
        'irrigation': req.irrigation_type, 'area_acres': req.acreage,
        'reference_year': req.year_start, 'usd_lkr_rate': req.usd_lkr_rate,
        'require_full_land': True,
    }, req.cash_budget_lkr, max_crops=2, field_comparison=True)
    baseline = plan.get('baseline') or {}
    if baseline.get('status') != 'success':
        raise HTTPException(503, 'The baseline cost estimate is unavailable.')
    original = [{
        'crop': req.crop, 'area_acres': req.acreage,
        'cash_cost_lkr': baseline['predicted_cost']['cash_cost_lkr'],
        'economic_cost_lkr': baseline['predicted_cost']['economic_cost_lkr'],
    }]
    full_split = plan['plans'].get('2')
    split = full_split or plan.get('partial_split')
    return {'cash_budget_lkr': plan['budget_lkr'], 'original': original,
            'split': split['plots'] if split else None,
            'unplanted_area_acres': split['unplanted_area_acres'] if split else None,
            'minimum_full_split_budget_lkr': plan.get('minimum_full_split_budget'),
            'eligible_crops': [row['crop'] for row in plan['candidates']],
            'reference_years': plan['reference_window_years']}


# -----------------------------------------------------------------------------
# Module 3: Combined Farmer Profit Advisory Engine
# -----------------------------------------------------------------------------

@app.post("/api/advisory-predict")
def predict_farmer_advisory(req: AdvisoryRequest):
    if predict_with_interval_fn is None or forecaster_service is None:
        raise HTTPException(status_code=503, detail="Prediction models are still loading or unavailable.")

    # Reject unobserved survey combinations without altering the requested location.
    valid_dists = validate_cost_survey_combination(req.crop, req.district, req.season, req.irrigation_type)
    effective_district = req.district

    # 1. LIVE ML COST PREDICTION
    cost_input = {
        'District': effective_district,
        'Crop': req.crop,
        'Season': req.season,
        'Irrigation_Type': req.irrigation_type,
        'Year_Start': req.year_start,
        'USD_LKR_Rate': req.usd_lkr_rate,
        'Prev_Season_Total_Cost_Incl_Imputed': np.nan
    }
    
    cost_pred_obj, profile = resolve_cost_prediction(cost_input)
    predicted_cost_incl_ac = float(cost_pred_obj.predicted_cost)
    cost_interval_80 = {"low": float(cost_pred_obj.interval_low), "high": float(cost_pred_obj.interval_high)}
    top_cost_drivers = cost_pred_obj.top_drivers
    cash_ratio = profile['cash_ratio']
    bench_yield = profile['benchmark_yield_kg_ac']

    subset_c = joined_df[joined_df['Crop'].str.lower() == req.crop.lower()]
    bench_farm_price = float(subset_c['Farm_Gate_Price_LKR_kg'].median()) if not subset_c.empty else 140.0

    predicted_cost_excl_ac = predicted_cost_incl_ac * cash_ratio

    # 2. LIVE ML PRICE FORECAST
    mapped_veg = COC_TO_FORECASTER_MAP.get(req.crop, req.crop)
    try:
        price_fc = forecaster_service.get_forecast(
            vegetable=mapped_veg,
            horizon=req.forecast_horizon_weeks,
            model="selected"
        )
        point_retail_price = float(price_fc['point_forecast'])
        interval_80_price = price_fc.get('interval_80', None)
        model_used_price = price_fc.get('model_used', 'AutoARIMA')
        last_observed_p = float(price_fc.get('last_observed_price', point_retail_price))
        if not math.isfinite(point_retail_price) or point_retail_price <= 0:
            raise ValueError("Invalid retail forecast")
    except Exception as e:
        logger.error(f"Price forecast failed for {mapped_veg}: {e}")
        raise HTTPException(status_code=503, detail="Retail price forecast is unavailable. Please retry later.") from e

    market_price = req.custom_market_price if req.custom_market_price is not None else point_retail_price
    uses_retail_proxy = req.custom_market_price is None
    target_date = price_fc.get('target_date')
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    try:
        stale_forecast = datetime.fromisoformat(target_date).date() < today if target_date else None
    except (ValueError, TypeError):
        stale_forecast = None
    scenario_note = (
        "Illustrative scenario, not a validated profit forecast or selling recommendation. "
        + ("The market channel uses a retail forecast as a proxy; farmers may receive a different wholesale price. Enter a quoted market selling price to compare actual offers. "
           if uses_retail_proxy else "The market channel uses your quoted selling price; actual proceeds, yield, and costs may differ. ")
        + ("The retail forecast target date is in the past. " if stale_forecast else "")
        + "The collector price is a historical crop-level survey median unless you supply an offer."
    )

    # 3. YIELD & ACREAGE PRODUCTION (Dual-Tier Yield & Scale Sensitivity)
    adj = apply_yield_and_scale_adjustment(
        base_cost_per_acre=predicted_cost_incl_ac,
        benchmark_yield_kg_ac=bench_yield,
        expected_yield_kg_ac=req.custom_yield_kg,
        acreage=req.acreage,
        harvest_cost_share=0.30
    )

    adjusted_cost_incl_ac = adj['adjusted_cost_per_acre']
    adjusted_cost_excl_ac = round(adjusted_cost_incl_ac * cash_ratio, 2)
    total_cost_incl = adj['total_cost']
    total_cost_excl = round(total_cost_incl * cash_ratio, 2)

    yield_per_acre = adj['yield_per_acre']
    total_yield_kg = adj['total_harvest_kg']

    cash_floor_kg = total_cost_excl / total_yield_kg if total_yield_kg > 0 else 0.0
    econ_floor_kg = total_cost_incl / total_yield_kg if total_yield_kg > 0 else 0.0

    farm_gate_price = req.custom_buyer_price if req.custom_buyer_price is not None else bench_farm_price

    # 4. VEHICLE LOGISTICS & ROUTING
    routes = distances_df[distances_df['farm_district'].str.lower() == effective_district.lower()]
    if req.target_economic_centre:
        match_route = routes[routes['target_economic_centre'].str.lower() == req.target_economic_centre.lower()]
        if not match_route.empty:
            distance_km = float(match_route.iloc[0]['one_way_distance_km'])
            selected_ec = match_route.iloc[0]['target_economic_centre']
        else:
            selected_ec = req.target_economic_centre
            distance_km = 35.0
    else:
        selected_ec = routes.iloc[0]['target_economic_centre'] if not routes.empty else "Dambulla Dedicated Economic Centre"
        distance_km = float(routes.iloc[0]['one_way_distance_km']) if not routes.empty else 85.0

    v_match = vehicles_df[vehicles_df['vehicle_id'].str.lower() == req.vehicle_id.lower()]
    if v_match.empty:
        v_match = vehicles_df.iloc[1:2]
    v_info = v_match.iloc[0]

    payload_kg = float(v_info['payload_kg'])
    km_per_l = float(v_info['km_per_l_avg'])
    fuel_type = str(v_info['fuel_type'])
    fuel_price = req.diesel_price if fuel_type == "Diesel" else req.petrol_price

    trips = max(1, math.ceil(total_yield_kg / payload_kg))
    round_trip_dist_km = 2.0 * distance_km
    total_dist_km = trips * round_trip_dist_km

    fuel_litres = total_dist_km / km_per_l
    fuel_cost_lkr = fuel_litres * fuel_price
    wear_cost_lkr = total_dist_km * 8.0
    gate_fees_lkr = trips * 600.0
    total_logistics_lkr = fuel_cost_lkr + wear_cost_lkr + gate_fees_lkr
    logistics_cost_per_kg = total_logistics_lkr / total_yield_kg if total_yield_kg > 0 else 0.0

    # 5. CHANNEL COMPARISON
    # Channel A: Farm Gate Buyer
    gross_rev_buyer = total_yield_kg * farm_gate_price
    net_cash_buyer = gross_rev_buyer - total_cost_excl
    net_econ_buyer = gross_rev_buyer - total_cost_incl
    cash_margin_buyer_pct = (net_cash_buyer / gross_rev_buyer * 100.0) if gross_rev_buyer > 0 else 0.0
    econ_margin_buyer_pct = (net_econ_buyer / gross_rev_buyer * 100.0) if gross_rev_buyer > 0 else 0.0

    # Channel B: Economic Centre
    effective_market_yield_kg = total_yield_kg * (1.0 - (req.post_harvest_loss_pct / 100.0))
    gross_market_nominal = effective_market_yield_kg * market_price
    net_rev_market = gross_market_nominal - total_logistics_lkr
    net_cash_market = net_rev_market - total_cost_excl
    net_econ_market = net_rev_market - total_cost_incl
    cash_margin_market_pct = (net_cash_market / gross_market_nominal * 100.0) if gross_market_nominal > 0 else 0.0
    econ_margin_market_pct = (net_econ_market / gross_market_nominal * 100.0) if gross_market_nominal > 0 else 0.0

    profit_diff_econ = net_econ_market - net_econ_buyer
    profit_diff_cash = net_cash_market - net_cash_buyer
    profit_diff_pct = (profit_diff_econ / gross_rev_buyer * 100.0) if gross_rev_buyer > 0 else 0.0
    max_allowable_freight = ((gross_market_nominal - gross_rev_buyer) / total_yield_kg) if total_yield_kg > 0 else 0.0
    farm_share_pct = (farm_gate_price / point_retail_price * 100.0) if point_retail_price > 0 else 0.0

    # 6. LEAFY GREENS SIDE INCOME
    leafy_data = {
        "enabled": req.enable_leafy,
        "crop_name": req.leafy_crop,
        "perches": req.leafy_perches,
        "price_per_bunch": 0.0,
        "gross_revenue_lkr": 0.0,
        "net_income_lkr": 0.0,
        "cycle_income_lkr": 0.0
    }

    if req.enable_leafy:
        leafy_sub = prices_long_df[prices_long_df['product_name'] == req.leafy_crop]
        if not leafy_sub.empty:
            recent_p = leafy_sub[leafy_sub['year'] >= 2024]['price_lkr']
            avg_leafy_p = float(recent_p.mean()) if not recent_p.empty else float(leafy_sub['price_lkr'].mean())
        else:
            avg_leafy_p = 65.0

        bunches_per_cycle = req.leafy_perches * 35.0
        total_bunches = bunches_per_cycle * 4
        l_gross = total_bunches * avg_leafy_p
        l_cycle = bunches_per_cycle * avg_leafy_p
        l_cost = req.leafy_perches * 800.0
        l_net = l_gross - l_cost

        leafy_data.update({
            "price_per_bunch": round(avg_leafy_p, 2),
            "gross_revenue_lkr": round(l_gross, 2),
            "net_income_lkr": round(l_net, 2),
            "cycle_income_lkr": round(l_cycle, 2)
        })

    # 7. CONFIDENT COST BREAKDOWN & FINANCIAL ITEMS (Summing exactly to Total Economic Outlay)

    farm_cost = total_cost_incl
    transport_cost = total_logistics_lkr
    total_outlay = farm_cost + transport_cost

    labour_amount = round(farm_cost * (profile['labour_pct'] / 100.0))
    material_amount = round(farm_cost * (profile['material_pct'] / 100.0))
    machinery_amount = round(farm_cost - labour_amount - material_amount)
    transport_amount = round(transport_cost)

    # Normalized percentages summing to exactly 100.0% of total economic outlay
    labour_pct_outlay = round((labour_amount / total_outlay) * 100.0, 1) if total_outlay > 0 else 0.0
    material_pct_outlay = round((material_amount / total_outlay) * 100.0, 1) if total_outlay > 0 else 0.0
    machinery_pct_outlay = round((machinery_amount / total_outlay) * 100.0, 1) if total_outlay > 0 else 0.0
    transport_pct_outlay = round(100.0 - labour_pct_outlay - material_pct_outlay - machinery_pct_outlay, 1) if total_outlay > 0 else 0.0

    cost_breakdown_donut = [
        {"name": "Labour (Farm Operations)", "amount": labour_amount, "pct": labour_pct_outlay, "color": "#f59e0b"},
        {"name": "Materials & Inputs", "amount": material_amount, "pct": material_pct_outlay, "color": "#10b981"},
        {"name": "Machinery & Equipment", "amount": machinery_amount, "pct": machinery_pct_outlay, "color": "#8b5cf6"},
        {"name": "Transport & Market Logistics", "amount": transport_amount, "pct": transport_pct_outlay, "color": "#06b6d4"}
    ]

    financial_table_rows = [
        {"item": "Labour (Hired & Family Operations)", "icon": "users", "rate": f"{req.acreage * 12:.0f} person-days field operations", "cost": labour_amount},
        {"item": "Materials & Inputs (Seeds, Fertilizer, Agro-chemicals)", "icon": "package", "rate": "Certified seeds, basal/top fertilizers & crop protection", "cost": material_amount},
        {"item": "Machinery & Equipment Hire", "icon": "truck", "rate": "Land preparation, tractor & sprayer hours", "cost": machinery_amount},
        {"item": "Transport & Market Logistics", "icon": "map-pin", "rate": f"{distance_km:.0f} km ({trips} trips via {v_info['vehicle_name']})", "cost": transport_amount}
    ]

    # 8. PROFIT TRAJECTORY WEEKS (For Line Chart)
    profit_trajectory_weeks = []

    # Grounded scenario context; no unsupported agronomic or price-spread claims.
    recommendations = [
        {"id": "price", "title": "Check the selling price basis", "text": scenario_note},
        {"id": "transport", "title": "Transport assumptions",
         "text": f"This scenario uses {trips} round trips over {distance_km:.0f} km each way, costing Rs {total_logistics_lkr:,.0f} in fuel, wear, and gate fees."}
    ]

    return {
        "status": "success",
        "model_mode": "ILLUSTRATIVE_SCENARIO",
        "evidence": {
            "profit_status": "illustrative_scenario",
            "recommendation_validated": False,
            "uses_retail_proxy": uses_retail_proxy,
            "forecast_stale": stale_forecast,
            "note": scenario_note
        },
        "inputs": {
            "crop": req.crop,
            "district": effective_district,
            "requested_district": req.district,
            "valid_districts": valid_dists,
            "season": req.season,
            "year_start": req.year_start,
            "usd_lkr_rate": req.usd_lkr_rate,
            "irrigation_type": req.irrigation_type,
            "forecast_horizon_weeks": req.forecast_horizon_weeks,
            "acreage": req.acreage,
            "vehicle_name": v_info['vehicle_name'],
            "target_economic_centre": selected_ec
        },
        "cost_prediction": {
            "predicted_cost_incl_imputed_ac": round(adjusted_cost_incl_ac, 2),
            "predicted_cost_excl_cash_ac": round(adjusted_cost_excl_ac, 2),
            "base_planning_cost_incl_imputed_ac": round(predicted_cost_incl_ac, 2),
            "base_planning_cost_excl_cash_ac": round(predicted_cost_excl_ac, 2),
            "total_cost_incl_imputed": round(total_cost_incl, 2),
            "total_cost_excl_cash": round(total_cost_excl, 2),
            "cost_per_kg_produced": round(total_cost_incl / total_yield_kg if total_yield_kg > 0 else 0, 2),
            "yield_sensitivity_factor": adj['harvest_factor'],
            "economies_of_scale_factor": adj['scale_factor'],
            "yield_delta_pct": adj['yield_delta_pct'],
            "interval_80": cost_interval_80,
            "top_drivers": top_cost_drivers,
            "model_version": getattr(cost_pred_obj, 'model_version', cost_model_version),
            "model_algorithm": "ExtraTreesRegressor (Champion)"
        },
        "price_forecast": {
            "price_basis": "retail",
            "unit": "LKR/kg",
            "origin_date": price_fc.get('origin_date'),
            "target_date": target_date,
            "stale": stale_forecast,
            "product_name": mapped_veg,
            "horizon_weeks": req.forecast_horizon_weeks,
            "point_forecast_lkr_kg": round(point_retail_price, 2),
            "interval_80": interval_80_price,
            "last_observed_price": round(last_observed_p, 2),
            "model_used": model_used_price
        },
        "production_and_logistics": {
            "yield_kg_per_acre": round(yield_per_acre, 1),
            "total_harvest_kg": round(total_yield_kg, 1),
            "cash_floor_kg": round(cash_floor_kg, 2),
            "economic_floor_kg": round(econ_floor_kg, 2),
            "vehicle_name": v_info['vehicle_name'],
            "fuel_type": fuel_type,
            "payload_kg": payload_kg,
            "one_way_distance_km": round(distance_km, 1),
            "trips_required": trips,
            "fuel_litres_consumed": round(fuel_litres, 2),
            "fuel_cost_lkr": round(fuel_cost_lkr, 2),
            "wear_maintenance_lkr": round(wear_cost_lkr, 2),
            "market_gate_fees_lkr": round(gate_fees_lkr, 2),
            "total_logistics_lkr": round(total_logistics_lkr, 2),
            "logistics_cost_per_kg": round(logistics_cost_per_kg, 2)
        },
        "pricing_context": {
            "market_selling_price_lkr_kg": round(market_price, 2),
            "market_price_basis": "retail_proxy" if uses_retail_proxy else "user_quote",
            "farm_gate_price_basis": "user_quote" if req.custom_buyer_price is not None else "historical_crop_median",
            "farm_gate_price_lkr_kg": round(farm_gate_price, 2),
            "retail_market_price_lkr_kg": round(point_retail_price, 2),
            "spread_lkr_kg": round(point_retail_price - farm_gate_price, 2),
            "farmer_share_of_retail_pct": round(farm_share_pct, 1)
        },
        "channel_a_buyer": {
            "channel_name": "Sell to Collector at Farm Gate",
            "farm_gate_price_lkr_kg": round(farm_gate_price, 2),
            "total_harvest_kg": round(total_yield_kg, 1),
            "gross_revenue_lkr": round(gross_rev_buyer, 2),
            "transport_deduction_lkr": 0.0,
            "net_cash_profit_lkr": round(net_cash_buyer, 2),
            "net_economic_profit_lkr": round(net_econ_buyer, 2),
            "cash_margin_pct": round(cash_margin_buyer_pct, 1),
            "econ_margin_pct": round(econ_margin_buyer_pct, 1)
        },
        "channel_b_market": {
            "channel_name": f"Transport to {selected_ec}",
            "selling_price_lkr_kg": round(market_price, 2),
            "price_basis": "retail_proxy" if uses_retail_proxy else "user_quote",
            "retail_market_price_lkr_kg": round(point_retail_price, 2),
            "total_harvest_kg": round(total_yield_kg, 1),
            "effective_market_yield_kg": round(effective_market_yield_kg, 1),
            "spoilage_loss_pct": req.post_harvest_loss_pct,
            "spoilage_loss_kg": round(total_yield_kg * (req.post_harvest_loss_pct / 100.0), 1),
            "gross_revenue_nominal_lkr": round(gross_market_nominal, 2),
            "logistics_deduction_lkr": round(total_logistics_lkr, 2),
            "trips_required": trips,
            "net_cash_profit_lkr": round(net_cash_market, 2),
            "net_economic_profit_lkr": round(net_econ_market, 2),
            "cash_margin_pct": round(cash_margin_market_pct, 1),
            "econ_margin_pct": round(econ_margin_market_pct, 1)
        },
        "channel_decision": {
            "preferred_channel": None,
            "recommendation_validated": False,
            "scenario_higher_return_channel": "market" if profit_diff_econ > 0 else "buyer",
            "profit_advantage_econ_lkr": round(profit_diff_econ, 2),
            "profit_advantage_cash_lkr": round(profit_diff_cash, 2),
            "profit_advantage_pct": round(profit_diff_pct, 1),
            "max_allowable_freight_per_kg": round(max_allowable_freight, 2),
            "recommendation_text": scenario_note
        },
        "leafy_side_income": leafy_data,
        "cost_breakdown_donut": cost_breakdown_donut,
        "financial_table_rows": financial_table_rows,
        "profit_trajectory_weeks": profit_trajectory_weeks,
        "ai_recommendations": recommendations,
        "household_total_economic_lkr": round(net_econ_market + leafy_data["net_income_lkr"] if profit_diff_econ > 0 else net_econ_buyer + leafy_data["net_income_lkr"], 2),
        "household_total_cash_lkr": round(net_cash_market + leafy_data["net_income_lkr"] if profit_diff_econ > 0 else net_cash_buyer + leafy_data["net_income_lkr"], 2)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("profit_engine.api:app", host="0.0.0.0", port=8000, reload=False)
