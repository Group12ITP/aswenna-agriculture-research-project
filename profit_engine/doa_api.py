"""Read-only, cached references from the public Department of Agriculture gateway."""
import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from time import monotonic
from uuid import uuid4

import httpx
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/doa", tags=["DOA references"])
logger = logging.getLogger(__name__)
BASE = "https://data.doa.gov.lk/cropix/api/v1"
DOCS = "https://www.apiweb.doa.gov.lk/docs"
CROPS = "/crop-details/crops"
DISTRICTS = "/admin-divisions/districts"
SEASONS = "/geo-data/agriculture-seasons/all-seasons"
VARIETIES = "/crop-details/crop-varieties/crop/cropId"
HISTORY = "/historical-district-crop-cultivations/district-cultivation-by-year"
CACHE_DIR = Path(__file__).resolve().parents[1] / ".runtime" / "doa-reference-v1"
TTL = timedelta(days=1)
_cache = {}
_retry_after = {}
_locks = {}
_guard = Lock()

# Explicit aliases where the local name describes the same reference crop.
# Leave ambiguous names unmatched (for example Chilli vs. Green Chilli).
ALIASES = {"kurakkan": "finger millet", "groundnut": "ground nut", "soybean": "soya bean"}


def _text(value):
    return value.strip() if isinstance(value, str) and 0 < len(value.strip()) <= 180 else None


def _date(value):
    return date.fromisoformat(value[:10]).isoformat() if isinstance(value, str) else None


def _normalize(kind, row):
    if kind == "crops":
        if type(row["id"]) is not int or not re.fullmatch(r"\d+(?:/\d+)+", row["cropId"]):
            raise ValueError("Invalid crop identifier")
        return dict(id=row["id"], code=row["cropId"], name=_text(row["description"]))
    if kind == "districts":
        if type(row["id"]) is not int or not re.fullmatch(r"\d+-\d+", row["code"]):
            raise ValueError("Invalid district identifier")
        return dict(id=row["id"], code=row["code"], name=_text(row["name"]))
    if kind == "seasons":
        start, end = _date(row["startDate"]), _date(row["endDate"])
        if not start or not end or start > end or type(row["year"]) is not int:
            raise ValueError("Invalid agriculture season")
        return dict(code=_text(row["code"]), name=_text(row["seasonName"]),
                    year=row["year"], start=start, end=end)
    if kind == "varieties":
        bearing = row.get("bearingPeriodInDays")
        if not isinstance(bearing, (int, float)) or isinstance(bearing, bool) or not 0 < bearing <= 36500:
            bearing = None
        return dict(code=_text(row["varietyId"]), name=_text(row["varietyName"]),
                    maturity=_text(row.get("maturityTime")), bearing_days=bearing,
                    seed_requirement=_text(row.get("seedRequirement")))
    year = int(row["year"])
    if not 1900 <= year <= 2100:
        raise ValueError("Invalid cultivation year")
    return {"year": year}


def _fetch(kind, path, params, page_size, expected_crop):
    rows = []
    deadline = monotonic() + 12
    with httpx.Client(timeout=httpx.Timeout(5, connect=3), follow_redirects=False) as client:
        for page in range(10):
            if monotonic() >= deadline:
                raise ValueError("DOA pagination exceeded time budget")
            query = {**params, "page": page, "size": page_size} if page_size else params
            response = client.get(BASE + path, params=query)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or data.get("resultStatus") != "SUCCESSFUL":
                raise ValueError("Unexpected DOA response status")
            payload = data.get("payloadDto")
            if not isinstance(payload, list):
                raise ValueError("Unexpected DOA list")
            for row in payload:
                if expected_crop and row["cropDTO"]["cropId"] != expected_crop:
                    raise ValueError("DOA crop filter returned an unrelated variety")
                item = _normalize(kind, row)
                if kind != "history" and not all(item.get(key) for key in ("code", "name")):
                    raise ValueError("DOA record is missing its identity")
                rows.append(item)
            total = data.get("totalPages", 0)
            if page_size and (type(total) is not int or total < 0
                              or (total and data.get("number", 0) != page)):
                raise ValueError("Unexpected DOA pagination")
            if not page_size or total == 0 or page + 1 >= total:
                # Preserve the previous data if a core catalogue unexpectedly disappears.
                if not rows and kind in {"crops", "districts", "seasons"}:
                    raise ValueError("DOA catalogue was empty")
                return rows
            if not payload:
                raise ValueError("Unexpected DOA pagination")
    raise ValueError("DOA page limit exceeded")


def _snapshot(kind, path, doc, *, suffix="", params=None, page_size=None, expected_crop=None):
    key = kind + suffix
    with _guard:
        lock = _locks.setdefault(key, Lock())
    with lock:
        file = CACHE_DIR / (key + ".json")
        saved = _cache.get(key)
        if saved is None:
            try:
                candidate = json.loads(file.read_text(encoding="utf-8"))
                saved = (datetime.fromisoformat(candidate["retrieved_at"]), candidate["records"])
                if saved[0].tzinfo is None or not isinstance(saved[1], list):
                    saved = None
            except (OSError, ValueError, TypeError, KeyError):
                saved = None
        now = datetime.now(timezone.utc)
        if (saved is None or now - saved[0] >= TTL) and monotonic() >= _retry_after.get(key, 0):
            try:
                records = _fetch(kind, path, params or {}, page_size, expected_crop)
                saved = (datetime.now(timezone.utc), records)
                try:
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    temporary = file.with_suffix("." + uuid4().hex + ".tmp")
                    try:
                        temporary.write_text(json.dumps({"retrieved_at": saved[0].isoformat(), "records": records}), encoding="utf-8")
                        temporary.replace(file)
                    finally:
                        temporary.unlink(missing_ok=True)
                except OSError:
                    logger.warning("Could not persist DOA reference: %s", kind)
            except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
                _retry_after[key] = monotonic() + 300
                logger.warning("DOA %s refresh failed: %s", kind, type(exc).__name__)
        if saved is None:
            return None
        _cache[key] = saved
        return {"records": saved[1], "retrieved_at": saved[0].isoformat(),
                "stale": now - saved[0] >= TTL, "documentation": DOCS + doc}


def _match(snapshot, name):
    matches = [row for row in snapshot["records"] if row["name"].casefold() == name.strip().casefold()]
    return matches[0] if len(matches) == 1 else None


def _crop(name):
    data = _snapshot("crops", CROPS, "/crop-details", page_size=150)
    return data, _match(data, ALIASES.get(name.strip().casefold(), name)) if data else None


def _district(name):
    data = _snapshot("districts", DISTRICTS, "/geographical-structure", page_size=30)
    return data, _match(data, name) if data else None


def _source(data):
    return {key: value for key, value in data.items() if key != "records"}


@router.get("/varieties")
def variety_reference(crop: str = Query(min_length=1, max_length=80)):
    catalogue, match = _crop(crop)
    if catalogue is None:
        raise HTTPException(503, "DOA crop reference is temporarily unavailable.")
    if match is None:
        return {"crop": None, "varieties": [], "source": _source(catalogue)}
    code = match["code"]
    data = _snapshot("varieties", VARIETIES, "/crop-details", suffix=f"-{match['id']}",
                     params={"cropId": code}, page_size=100, expected_crop=code)
    if data is None:
        raise HTTPException(503, "DOA crop reference is temporarily unavailable.")
    return {"crop": match, "varieties": data["records"], "source": _source(data)}


@router.get("/planning")
def planning_reference(district: str = Query(min_length=1, max_length=80),
                       season: str = Query(pattern="^(maha|yala)$"),
                       year: int = Query(ge=1900, le=2100)):
    districts, match = _district(district)
    seasons = _snapshot("seasons", SEASONS, "/agriculture-season")
    candidates = [row for row in seasons["records"] if row["year"] == year
                  and season in re.findall(r"[a-z]+", row["code"].casefold())] if seasons else []
    if districts is None and seasons is None:
        raise HTTPException(503, "DOA planning reference is temporarily unavailable.")
    return {"district": match, "district_source": _source(districts) if districts else None,
            "season": candidates[0] if len(candidates) == 1 else None,
            "season_source": _source(seasons) if seasons else None}


@router.get("/cultivation-history")
def cultivation_history(crop: str = Query(min_length=1, max_length=80),
                        district: str = Query(min_length=1, max_length=80)):
    crops, crop_match = _crop(crop)
    districts, district_match = _district(district)
    if crops is None or districts is None:
        raise HTTPException(503, "DOA cultivation history is temporarily unavailable.")
    if not crop_match or not district_match:
        return {"years": [], "source": None}
    crop_id, district_id = crop_match["id"], district_match["id"]
    data = _snapshot("history", f"{HISTORY}/cropId/{crop_id}/districtId/{district_id}",
                     "/crop-look-historical", suffix=f"-{crop_id}-{district_id}")
    if data is None:
        raise HTTPException(503, "DOA cultivation history is temporarily unavailable.")
    return {"years": sorted({row["year"] for row in data["records"]}, reverse=True), "source": _source(data)}
