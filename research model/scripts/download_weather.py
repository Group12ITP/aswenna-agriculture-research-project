"""
Download daily weather data (rainfall PRECTOTCORR, temperature T2M) from NASA POWER API
for each district in data/district_coordinates.csv over 2001-2025.
Caches raw JSON responses in data/weather_raw/.
"""
import os
import sys
import time
import json
import re
import urllib.request
import urllib.error
from pathlib import Path
import pandas as pd

API_ENDPOINT = "https://power.larc.nasa.gov/api/temporal/daily/point"
START_DATE = "20010101"
END_DATE = "20251231"
PARAMETERS = "T2M,PRECTOTCORR"
COMMUNITY = "AG"

def sanitize_filename(name: str) -> str:
    """Sanitize district name for filesystem storage."""
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

def download_district_weather(lat: float, lon: float, cache_path: Path, max_retries: int = 3) -> bool:
    if cache_path.exists() and cache_path.stat().st_size > 1000:
        print(f"  [Cache hit] {cache_path.name}")
        return True

    url = (
        f"{API_ENDPOINT}?parameters={PARAMETERS}&community={COMMUNITY}"
        f"&longitude={lon:.4f}&latitude={lat:.4f}&start={START_DATE}&end={END_DATE}&format=JSON"
    )

    headers = {"User-Agent": "Antigravity-Research/1.0 (NASA POWER Client)"}
    req = urllib.request.Request(url, headers=headers)

    for attempt in range(1, max_retries + 1):
        try:
            print(f"  Fetching: lat={lat:.4f}, lon={lon:.4f} (attempt {attempt})...")
            with urllib.request.urlopen(req, timeout=45) as resp:
                if resp.status == 200:
                    data = resp.read()
                    # Validate JSON parseable
                    parsed = json.loads(data.decode("utf-8"))
                    if "properties" in parsed and "parameter" in parsed["properties"]:
                        cache_path.parent.mkdir(parents=True, exist_ok=True)
                        cache_path.write_bytes(data)
                        print(f"  Saved -> {cache_path}")
                        return True
                    else:
                        print(f"  Unexpected payload format: {list(parsed.keys())}")
        except urllib.error.HTTPError as e:
            print(f"  HTTP Error {e.code}: {e.reason}")
        except Exception as e:
            print(f"  Error: {e}")
        time.sleep(2 * attempt)

    return False

def main():
    coord_file = Path("data/district_coordinates.csv")
    if not coord_file.exists():
        print(f"Error: {coord_file} not found.")
        sys.exit(1)

    df_coords = pd.read_csv(coord_file)
    raw_dir = Path("data/weather_raw")
    raw_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading NASA POWER weather for {len(df_coords)} districts ({START_DATE} to {END_DATE})...")
    
    success_count = 0
    failed = []

    for _, row in df_coords.iterrows():
        d_name = row["district"]
        lat = float(row["lat"])
        lon = float(row["lon"])
        safe_name = sanitize_filename(d_name)
        cache_path = raw_dir / f"{safe_name}.json"
        
        print(f"\nProcessing {d_name} ({safe_name}):")
        ok = download_district_weather(lat, lon, cache_path)
        if ok:
            success_count += 1
        else:
            failed.append(d_name)
        time.sleep(1.0)  # Courtesy pause for NASA POWER rate limits

    print(f"\nSummary: {success_count}/{len(df_coords)} districts downloaded and cached.")
    if failed:
        print(f"Failed districts: {failed}")
        print("\nIf network is offline, run manually when connected:")
        print(f"  python scripts/download_weather.py")
        sys.exit(1)

if __name__ == "__main__":
    main()
