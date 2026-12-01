"""
Harvest Logistics Estimation Tool (agent/tools/logistics_tool.py)
=================================================================
Calculates transport requirements, round trips, fuel volume, wear costs,
and market unloading fees for transporting agricultural produce to Dedicated Economic Centres.
"""

import math
from pathlib import Path
from typing import Optional, Dict, Any, List, Union
import pandas as pd
from pydantic import BaseModel, Field, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
PROFIT_DIR = WORKSPACE_ROOT / "profit_engine"

from agent.tools.normalizer import normalize_district

# Preload logistics tables
VEHICLES_CSV = PROFIT_DIR / "vehicles.csv"
DISTANCES_CSV = PROFIT_DIR / "district_distances.csv"
ECONOMIC_CENTRES_CSV = PROFIT_DIR / "economic_centres.csv"

_vehicles_df = pd.read_csv(VEHICLES_CSV) if VEHICLES_CSV.exists() else pd.DataFrame()
_distances_df = pd.read_csv(DISTANCES_CSV) if DISTANCES_CSV.exists() else pd.DataFrame()
_centres_df = pd.read_csv(ECONOMIC_CENTRES_CSV) if ECONOMIC_CENTRES_CSV.exists() else pd.DataFrame()

# Precompute vehicle map
VEHICLE_CATALOG: Dict[str, Dict[str, Any]] = {}
if not _vehicles_df.empty:
    for _, row in _vehicles_df.iterrows():
        v_id = str(row["vehicle_id"]).lower()
        VEHICLE_CATALOG[v_id] = {
            "vehicle_id": row["vehicle_id"],
            "vehicle_name": str(row["vehicle_name"]),
            "fuel_type": str(row["fuel_type"]),
            "km_per_l_avg": float(row["km_per_l_avg"]),
            "payload_kg": float(row["payload_kg"]),
            "typical_use": str(row["typical_use"])
        }


def _match_vehicle(name_or_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """Resolves vehicle ID or name substring to catalog entry."""
    if not name_or_id:
        return VEHICLE_CATALOG.get("dimo_batta_ht2")  # default workhorse

    cleaned = name_or_id.strip().lower()
    if cleaned in VEHICLE_CATALOG:
        return VEHICLE_CATALOG[cleaned]

    for v_id, meta in VEHICLE_CATALOG.items():
        if cleaned in meta["vehicle_name"].lower() or cleaned in v_id:
            return meta
        # Common aliases
        if "batta" in cleaned and "ht2" in v_id:
            return meta
        if "batti" in cleaned and "batti" in v_id:
            return meta
        if "three wheeler" in cleaned or "tuk" in cleaned or "three-wheeler" in cleaned:
            if "petrol" in cleaned and "petrol" in v_id:
                return meta
            if "diesel" in cleaned and "diesel" in v_id:
                return meta
            if "bajaj_re_petrol" in v_id:
                return meta
        if "lorry" in cleaned or "truck" in cleaned:
            if "shared_lorry" in v_id:
                return meta
    return None


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class LogisticsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    harvest_kg: float = Field(..., gt=0.0, description="Total fresh produce harvest weight to transport in kg (must be > 0)")
    farm_district: str = Field(..., description="Origin agrarian district (e.g. 'Badulla', 'Anuradhapura')")
    target_economic_centre: Optional[str] = Field(None, description="Destination Dedicated Economic Centre (e.g. 'Keppetipola Economic Centre'). If omitted, defaults to nearest regional terminal.")
    vehicle_type: Optional[str] = Field("dimo_batta_ht2", description="Vehicle ID or name (defaults to 'DIMO Batta HT2' 1-ton pickup)")
    diesel_price_lkr: Optional[float] = Field(315.0, ge=100.0, le=1000.0, description="Diesel pump price per liter in LKR")
    petrol_price_lkr: Optional[float] = Field(360.0, ge=100.0, le=1000.0, description="Petrol pump price per liter in LKR")
    custom_distance_km: Optional[float] = Field(None, gt=0.0, description="Optional road distance override in km (one-way)")


class VehicleDetails(BaseModel):
    vehicle_id: str
    vehicle_name: str
    fuel_type: str
    payload_capacity_kg: float
    fuel_economy_km_per_l: float
    fuel_price_lkr_per_litre: float


class LogisticsCostBreakdown(BaseModel):
    fuel_cost_lkr: float
    vehicle_wear_lkr: float
    market_gate_fees_lkr: float


class LogisticsOutput(BaseModel):
    status: str = "success"
    total_logistics_cost_lkr: float
    logistics_cost_per_kg_lkr: float
    trips_required: int
    one_way_distance_km: float
    round_trip_distance_km: float
    total_distance_traveled_km: float
    fuel_litres_consumed: float
    farm_district: str
    target_economic_centre: str
    vehicle: VehicleDetails
    breakdown: LogisticsCostBreakdown
    units: Dict[str, str] = {
        "total_cost": "LKR",
        "cost_per_kg": "LKR/kg",
        "distance": "km",
        "fuel": "litres",
        "weight": "kg"
    }
    source: str = "Aswenna Logistics & Routing Engine (profit_engine/vehicles.csv, district_distances.csv)"


# =============================================================================
# TOOL FUNCTION
# =============================================================================

def estimate_logistics(
    harvest_kg: float,
    farm_district: str,
    target_economic_centre: Optional[str] = None,
    vehicle_type: Optional[str] = "dimo_batta_ht2",
    diesel_price_lkr: Optional[float] = 315.0,
    petrol_price_lkr: Optional[float] = 360.0,
    custom_distance_km: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculates harvest transport trips, fuel liters, wear deductions, and terminal gate fees.

    Parameters:
    - harvest_kg: Total harvest weight in kg (must be > 0)
    - farm_district: Origin district
    - target_economic_centre: Destination trading market (defaults to primary regional hub)
    - vehicle_type: Fleet model ID or name (defaults to 'DIMO Batta HT2')
    - diesel_price_lkr / petrol_price_lkr: Pump fuel prices
    - custom_distance_km: Optional road distance override

    Returns structured logistics breakdown and cost per kg.
    """
    # 1. Pydantic validation
    try:
        validated_input = LogisticsInput(
            harvest_kg=harvest_kg,
            farm_district=farm_district,
            target_economic_centre=target_economic_centre,
            vehicle_type=vehicle_type,
            diesel_price_lkr=diesel_price_lkr,
            petrol_price_lkr=petrol_price_lkr,
            custom_distance_km=custom_distance_km
        )
    except Exception as e:
        return {
            "status": "error",
            "error_code": "VALIDATION_ERROR",
            "message": str(e)
        }

    # 2. Normalize district
    canonical_district = normalize_district(validated_input.farm_district)
    if not canonical_district:
        return {
            "status": "error",
            "error_code": "UNKNOWN_DISTRICT",
            "message": f"Farm district '{farm_district}' is not recognized as a valid Sri Lankan district."
        }

    # 3. Resolve Vehicle
    v_info = _match_vehicle(validated_input.vehicle_type)
    if not v_info:
        return {
            "status": "error",
            "error_code": "UNKNOWN_VEHICLE",
            "message": f"Vehicle '{vehicle_type}' is not recognized. Supported vehicles: {list(VEHICLE_CATALOG.keys())}."
        }

    payload_kg = v_info["payload_kg"]
    km_per_l = v_info["km_per_l_avg"]
    fuel_type = v_info["fuel_type"]
    fuel_price = validated_input.diesel_price_lkr if fuel_type == "Diesel" else validated_input.petrol_price_lkr

    # 4. Resolve Route & Distance
    one_way_km = None
    target_ec_name = None

    if validated_input.custom_distance_km:
        one_way_km = float(validated_input.custom_distance_km)
        target_ec_name = validated_input.target_economic_centre or "Custom Market Destination"
    else:
        # Look up in distance matrix
        routes = _distances_df[_distances_df["farm_district"].str.lower() == canonical_district.lower()]
        
        if validated_input.target_economic_centre:
            req_centre = validated_input.target_economic_centre.strip().lower()
            match = routes[routes["target_economic_centre"].str.lower().str.contains(req_centre)]
            if not match.empty:
                one_way_km = float(match.iloc[0]["one_way_distance_km"])
                target_ec_name = str(match.iloc[0]["target_economic_centre"])
            else:
                # Check all economic centres in master list
                all_match = _centres_df[_centres_df["economic_centre_name"].str.lower().str.contains(req_centre)]
                if not all_match.empty:
                    target_ec_name = str(all_match.iloc[0]["economic_centre_name"])
                    # Approximate national hub fallback
                    one_way_km = 85.0
                else:
                    return {
                        "status": "error",
                        "error_code": "UNKNOWN_ECONOMIC_CENTRE",
                        "message": (
                            f"Economic Centre '{validated_input.target_economic_centre}' was not found. "
                            f"Available routes from {canonical_district}: {routes['target_economic_centre'].tolist() if not routes.empty else 'Dambulla, Meegoda'}."
                        )
                    }
        else:
            # Pick default primary route
            if not routes.empty:
                primary = routes[routes["default_primary_choice"] == True]
                chosen = primary.iloc[0] if not primary.empty else routes.iloc[0]
                one_way_km = float(chosen["one_way_distance_km"])
                target_ec_name = str(chosen["target_economic_centre"])
            else:
                # Default national terminal (Dambulla)
                one_way_km = 85.0
                target_ec_name = "Dambulla Dedicated Economic Centre"

    # 5. Execute Logistics Formulation
    trips = max(1, math.ceil(validated_input.harvest_kg / payload_kg))
    round_trip_dist = 2.0 * one_way_km
    total_dist = trips * round_trip_dist

    fuel_litres = round(total_dist / km_per_l, 2)
    fuel_cost = round(fuel_litres * fuel_price, 2)
    wear_cost = round(total_dist * 8.0, 2)            # Rs 8.0/km wear & maintenance
    gate_fees = round(trips * 600.0, 2)               # Rs 600/trip terminal unloading fee

    total_cost = round(fuel_cost + wear_cost + gate_fees, 2)
    cost_per_kg = round(total_cost / validated_input.harvest_kg, 2)

    output = LogisticsOutput(
        total_logistics_cost_lkr=total_cost,
        logistics_cost_per_kg_lkr=cost_per_kg,
        trips_required=trips,
        one_way_distance_km=round(one_way_km, 1),
        round_trip_distance_km=round(round_trip_dist, 1),
        total_distance_traveled_km=round(total_dist, 1),
        fuel_litres_consumed=fuel_litres,
        farm_district=canonical_district,
        target_economic_centre=target_ec_name,
        vehicle=VehicleDetails(
            vehicle_id=v_info["vehicle_id"],
            vehicle_name=v_info["vehicle_name"],
            fuel_type=fuel_type,
            payload_capacity_kg=payload_kg,
            fuel_economy_km_per_l=km_per_l,
            fuel_price_lkr_per_litre=round(fuel_price, 2)
        ),
        breakdown=LogisticsCostBreakdown(
            fuel_cost_lkr=fuel_cost,
            vehicle_wear_lkr=wear_cost,
            market_gate_fees_lkr=gate_fees
        ),
        source="Aswenna Logistics & Routing Engine (profit_engine/vehicles.csv, district_distances.csv)"
    )

    return output.model_dump()
