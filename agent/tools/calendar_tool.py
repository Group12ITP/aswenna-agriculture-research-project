"""
Crop Calendar Tool (agent/tools/calendar_tool.py)
=================================================
Retrieves Department of Agriculture (DOA) / AFACI verified crop calendars
for specific agro-ecological zones, providing planting windows, recommended varieties,
operations schedules, fertilizer requirements, and pest management.
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any, List, Union
from pydantic import BaseModel, Field, ConfigDict

# Workspace paths
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
CALENDARS_DIR = WORKSPACE_ROOT / "src" / "data" / "calendars"
if not CALENDARS_DIR.exists():
    CALENDARS_DIR = WORKSPACE_ROOT / "profit_engine" / "frontend" / "src" / "data" / "calendars"

from agent.tools.normalizer import normalize_crop, normalize_zone, to_calendar_crop

# Registry of validated calendar files mapping (canonical_crop, zone) -> file path
CALENDAR_REGISTRY: Dict[str, Dict[str, List[Path]]] = {}

# Populate calendar registry from disk
if CALENDARS_DIR.exists():
    for fpath in CALENDARS_DIR.glob("**/*.json"):
        if fpath.name.endswith(".schema.json") or fpath.name == "ipm.json":
            continue
        try:
            with open(fpath, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            app_crop = data.get("app_crop") or data.get("crop")
            zones = data.get("zones", [])
            if not zones or not app_crop:
                continue
            if app_crop not in CALENDAR_REGISTRY:
                CALENDAR_REGISTRY[app_crop] = {}
            for z in zones:
                z_norm = z.lower().strip()
                if z_norm not in CALENDAR_REGISTRY[app_crop]:
                    CALENDAR_REGISTRY[app_crop][z_norm] = []
                CALENDAR_REGISTRY[app_crop][z_norm].append(fpath)
        except Exception:
            pass


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class CropCalendarInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crop: str = Field(..., description="Crop name (e.g. 'Paddy', 'Potato', 'Green Chilli', 'Chilli', 'වී')")
    zone: str = Field(..., description="Agro-ecological zone: 'dry', 'intermediate', or 'wet'")


class VarietyInfo(BaseModel):
    id: str
    name: str
    duration_days: Optional[Union[int, str, List[Any], Dict[str, Any]]] = None
    yield_range_kg_ac: Optional[Union[List[Any], Dict[str, Any], float]] = None
    notes: Optional[str] = None


class SeasonWindow(BaseModel):
    season: str
    plant_from: Dict[str, int]  # month, week
    plant_to: Dict[str, int]    # month, week
    confidence: Optional[str] = None


class CultivationScenario(BaseModel):
    scenario: str
    label: str
    cultivation_system: Optional[str] = None
    season_windows: List[SeasonWindow]
    varieties: List[VarietyInfo]
    operations_count: int


class CropCalendarOutput(BaseModel):
    status: str = "success"
    crop: str
    app_crop: str
    zone: str
    irrigation_types: List[str]
    source_file: str
    source_year: Optional[int] = None
    scenarios: List[CultivationScenario]
    recommended_varieties: List[VarietyInfo]
    operations_sample: List[Dict[str, Any]]
    fertilizer_schedule_summary: Optional[Dict[str, Any]] = None
    weather_summary: Optional[Union[List[Any], Dict[str, Any]]] = None
    risk_advice: Union[List[Any], Dict[str, Any]] = Field(default_factory=list)
    pests_diseases: Union[List[Any], Dict[str, Any]] = Field(default_factory=list)
    source: str


# =============================================================================
# TOOL FUNCTION
# =============================================================================

def get_crop_calendar(
    crop: str,
    zone: str
) -> Dict[str, Any]:
    """
    Retrieves official Department of Agriculture crop calendar for a crop and zone.

    Enforces strict zone policy: Never falls back across zones.
    Returns clear error object if crop has no calendar poster or zone is not covered.
    """
    # 1. Pydantic validation
    try:
        validated_input = CropCalendarInput(crop=crop, zone=zone)
    except Exception as e:
        return {
            "status": "error",
            "error_code": "VALIDATION_ERROR",
            "message": str(e)
        }

    # 2. Normalize inputs
    canonical_crop = normalize_crop(validated_input.crop)
    if not canonical_crop:
        return {
            "status": "error",
            "error_code": "UNKNOWN_CROP",
            "message": f"Crop '{crop}' was not recognized."
        }

    canonical_zone = normalize_zone(validated_input.zone)
    if not canonical_zone:
        return {
            "status": "error",
            "error_code": "INVALID_ZONE",
            "message": f"Zone '{zone}' is invalid. Permitted zones: 'dry', 'intermediate', 'wet'."
        }

    # 3. Check if crop has ANY validated calendar poster
    calendar_crop = to_calendar_crop(canonical_crop)
    # Check in registry under canonical_crop or calendar_crop
    matched_crop_key = None
    if canonical_crop in CALENDAR_REGISTRY:
        matched_crop_key = canonical_crop
    elif calendar_crop and calendar_crop in CALENDAR_REGISTRY:
        matched_crop_key = calendar_crop
    else:
        # Check all registry keys
        for k in CALENDAR_REGISTRY.keys():
            if k.lower() == canonical_crop.lower() or (calendar_crop and k.lower() == calendar_crop.lower()):
                matched_crop_key = k
                break

    if not matched_crop_key:
        return {
            "status": "error",
            "error_code": "NO_CALENDAR_FOR_CROP",
            "message": (
                f"No Department of Agriculture (DOA) crop calendar exists for '{canonical_crop}'. "
                f"Calendars exist only for 13 field and grain crops: {sorted(list(CALENDAR_REGISTRY.keys()))}. "
                f"Vegetables such as Tomato, Carrot, and Cabbage do not have official calendar posters."
            ),
            "details": {
                "requested_crop": crop,
                "canonical_crop": canonical_crop,
                "supported_crops_with_calendars": sorted(list(CALENDAR_REGISTRY.keys()))
            }
        }

    # 4. Check if calendar exists for the requested zone (Strict Zone Fallback Policy)
    crop_zones = CALENDAR_REGISTRY[matched_crop_key]
    if canonical_zone not in crop_zones:
        return {
            "status": "error",
            "error_code": "NO_CALENDAR_FOR_ZONE",
            "message": (
                f"No crop calendar exists for '{canonical_crop}' in the '{canonical_zone}' zone. "
                f"Verified zones for {canonical_crop}: {sorted(list(crop_zones.keys()))}. "
                f"Policy Rule: get_crop_calendar NEVER falls back across agro-ecological zones."
            ),
            "details": {
                "crop": canonical_crop,
                "requested_zone": canonical_zone,
                "available_zones": sorted(list(crop_zones.keys())),
                "policy": "Cross-zone fallback is prohibited by DOA agronomic recommendations."
            }
        }

    # 5. Load Calendar JSON File
    calendar_files = crop_zones[canonical_zone]
    primary_file = calendar_files[0]

    try:
        with open(primary_file, "r", encoding="utf-8") as fp:
            calendar_data = json.load(fp)
    except Exception as e:
        return {
            "status": "error",
            "error_code": "CALENDAR_FILE_ERROR",
            "message": f"Failed to read calendar file {primary_file.name}: {str(e)}"
        }

    # 6. Parse Scenarios & Varieties
    parsed_scenarios = []
    all_varieties = []
    sample_operations = []
    fertilizer_schedule = None

    for sc in calendar_data.get("scenarios", []):
        windows = []
        for w in sc.get("season_windows", []):
            windows.append(SeasonWindow(
                season=w.get("season", "Main"),
                plant_from=w.get("plant_from", {}),
                plant_to=w.get("plant_to", {}),
                confidence=w.get("confidence")
            ))

        varieties = []
        for v in sc.get("varieties", []):
            v_info = VarietyInfo(
                id=v.get("id", "var"),
                name=v.get("name", "Unknown"),
                duration_days=v.get("duration_days"),
                yield_range_kg_ac=v.get("yield_range_kg_ac"),
                notes=v.get("notes")
            )
            varieties.append(v_info)
            if v_info not in all_varieties:
                all_varieties.append(v_info)

        ops = sc.get("operations", [])
        if not sample_operations and ops:
            sample_operations = ops[:6]  # First few operations

        if not fertilizer_schedule and sc.get("fertilizer_schedule"):
            fertilizer_schedule = sc.get("fertilizer_schedule")

        parsed_scenarios.append(CultivationScenario(
            scenario=sc.get("scenario", "main"),
            label=sc.get("label", "Main Cultivation"),
            cultivation_system=sc.get("cultivation_system"),
            season_windows=windows,
            varieties=varieties,
            operations_count=len(ops)
        ))

    pests = calendar_data.get("pests_diseases", [])
    if isinstance(pests, list):
        pests = pests[:8]

    output = CropCalendarOutput(
        crop=calendar_data.get("crop", canonical_crop),
        app_crop=calendar_data.get("app_crop", canonical_crop),
        zone=canonical_zone,
        irrigation_types=calendar_data.get("irrigation", ["irrigated"]),
        source_file=calendar_data.get("source_file", primary_file.name),
        source_year=calendar_data.get("source_year", 2013),
        scenarios=parsed_scenarios,
        recommended_varieties=all_varieties,
        operations_sample=sample_operations,
        fertilizer_schedule_summary={"stages_count": len(fertilizer_schedule)} if fertilizer_schedule else None,
        weather_summary=calendar_data.get("weather_by_month"),
        risk_advice=calendar_data.get("risk_advice", []),
        pests_diseases=pests,
        source=f"Department of Agriculture Sri Lanka / AFACI Crop Calendar ({primary_file.name})"
    )

    return output.model_dump()
