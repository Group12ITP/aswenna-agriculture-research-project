import re
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter()
SHORT_PATHS = {"maps.app.goo.gl": r"/[A-Za-z0-9_-]{1,80}", "goo.gl": r"/maps/[A-Za-z0-9_-]{1,80}"}
MAP_HOST = re.compile(r"(?:(?:www\.|maps\.)?google\.(?:com|lk|co\.uk))")
UNRESOLVED = "Could not open the short link. Paste the full Google Maps or Apple Maps link."


class MapLink(BaseModel):
    url: str = Field(max_length=1000)


@router.post("/api/planning/map-link")
def resolve_map_link(payload: MapLink):
    try:
        source = urlsplit(payload.url)
    except ValueError as exc:
        raise HTTPException(400, detail=UNRESOLVED) from exc
    pattern = SHORT_PATHS.get(source.netloc)
    if source.scheme != "https" or not pattern or not re.fullmatch(pattern, source.path):
        raise HTTPException(400, detail=UNRESOLVED)

    try:
        # Resolve one redirect on an approved host. The destination is never fetched.
        with httpx.Client(timeout=5, follow_redirects=False) as client:
            with client.stream("GET", f"https://{source.netloc}{source.path}") as response:
                destination = response.headers.get("location", "") if response.is_redirect else ""
        target = urlsplit(destination)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail=UNRESOLVED) from exc
    if (target.scheme != "https" or not MAP_HOST.fullmatch(target.netloc)
            or (not target.path.startswith("/maps/") and target.path != "/maps"
                and not (target.netloc.startswith("maps.") and target.path == "/"))):
        raise HTTPException(422, detail=UNRESOLVED)
    return {"url": destination}
