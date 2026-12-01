"""
Feature Engineering: Climate and Policy Features per District x Year x Season

ASSUMPTIONS & SOURCES:
1. policy_ban:
   - Value: 1 for Year_Start in {2021, 2022}, else 0.
   - Source: Democratic Socialist Republic of Sri Lanka, Gazette Extraordinary No. 2226/48
     of 6 May 2021 [Imports and Exports (Control) Regulations No. 07 of 2021], which banned the
     importation of chemical fertilizers, pesticides, and weedicides. While partially relaxed
     in late 2021 / early 2022, severe supply shortages, quota disruptions, and price shocks persisted
     through the 2021/22 Maha and 2022 Yala cultivation cycles.
   - Assumption: All crops in cultivation years 2021 and 2022 operated under the chemical fertilizer
     import ban / supply shock shock regime.

2. Seasonal Windows (Pre-season & In-season):
   - Maha Season (starts October of Year_Start):
     * Pre-season (3 months before planting, known prior to budgeting): July 1 to September 30 of Year_Start.
     * In-season (realized cultivation cycle): October 1 of Year_Start to March 31 of Year_Start + 1.
   - Yala Season (starts April of Year_Start):
     * Pre-season (3 months before planting, known prior to budgeting): January 1 to March 31 of Year_Start.
     * In-season (realized cultivation cycle): April 1 to September 30 of Year_Start.
   - Assumption: Planting starts in October for Maha and April for Yala. The preceding 3 calendar months
     serve as the pre-season decision-making window.

3. Climatology (rain_clim, temp_clim):
   - Baseline period: 2001 to 2014 inclusive (14 seasons per district).
   - rain_clim: Historical mean realized in-season rainfall total (mm) over 2001-2014.
   - temp_clim: Historical mean realized in-season temperature (deg C) over 2001-2014.

4. Realized In-season Weather (ORACLE_ONLY):
   - Prefix: ORACLE_ONLY_
   - ORACLE_ONLY_rain_inseason: Cumulative daily rainfall (PRECTOTCORR in mm) over realized season.
   - ORACLE_ONLY_temp_inseason: Mean daily temperature (T2M in deg C) over realized season.
   - Restriction: Future information not known at planning time; strictly for research ablation,
     never deployed in the production budget planner.
   - Missing data: For Maha 2025, realized season completes in March 2026, which is outside the
     2001-2025 weather record. These values are left as NaN (not imputed).
"""
import json
import re
from pathlib import Path
from datetime import date, timedelta
import numpy as np
import pandas as pd

RAW_WEATHER_DIR = Path("data/weather_raw")
COORDINATES_FILE = Path("data/district_coordinates.csv")
OUTPUT_FILE = Path("data/season_features.csv")

YEARS = list(range(2001, 2026))  # 2001 to 2025 inclusive
SEASONS = ["Maha", "Yala"]
CLIM_YEARS = list(range(2001, 2015))  # 2001 to 2014 inclusive

def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

def daterange(start_date: date, end_date: date):
    curr = start_date
    while curr <= end_date:
        yield curr.strftime("%Y%m%d")
        curr += timedelta(days=1)

def compute_window_stats(prec_dict: dict, t2m_dict: dict, start_date: date, end_date: date):
    dates = list(daterange(start_date, end_date))
    # Check if all dates are present
    missing = [d for d in dates if d not in prec_dict or d not in t2m_dict]
    if missing:
        return np.nan, np.nan
    
    rain_vals = [prec_dict[d] for d in dates]
    temp_vals = [t2m_dict[d] for d in dates]
    
    # Check for fill values (-999)
    if any(r <= -900 for r in rain_vals) or any(t <= -900 for t in temp_vals):
        return np.nan, np.nan
        
    total_rain = sum(rain_vals)
    mean_temp = float(np.mean(temp_vals))
    return total_rain, mean_temp

def main():
    if not COORDINATES_FILE.exists():
        raise FileNotFoundError(f"{COORDINATES_FILE} not found.")
        
    dist_df = pd.read_csv(COORDINATES_FILE)
    districts = sorted(dist_df["district"].unique())
    print(f"Building features for {len(districts)} districts across {len(YEARS)} years (2001-2025)...")
    
    # 1. Load all district weather dicts
    weather_cache = {}
    for d in districts:
        safe_name = sanitize_filename(d)
        fpath = RAW_WEATHER_DIR / f"{safe_name}.json"
        if not fpath.exists():
            raise FileNotFoundError(f"Weather cache missing for {d}: {fpath}. Run download_weather.py first.")
        data = json.loads(fpath.read_text(encoding="utf-8"))
        prec = data["properties"]["parameter"]["PRECTOTCORR"]
        t2m = data["properties"]["parameter"]["T2M"]
        weather_cache[d] = (prec, t2m)

    # 2. First pass: compute in-season for 2001-2014 to get climatology
    clim_stats = {}  # (district, season) -> (rain_clim, temp_clim)
    for d in districts:
        prec, t2m = weather_cache[d]
        for s in SEASONS:
            rain_list = []
            temp_list = []
            for y in CLIM_YEARS:
                if s == "Maha":
                    start_d = date(y, 10, 1)
                    end_d = date(y + 1, 3, 31)
                else:  # Yala
                    start_d = date(y, 4, 1)
                    end_d = date(y, 9, 30)
                r, t = compute_window_stats(prec, t2m, start_d, end_d)
                if not np.isnan(r):
                    rain_list.append(r)
                if not np.isnan(t):
                    temp_list.append(t)
            clim_stats[(d, s)] = (float(np.mean(rain_list)), float(np.mean(temp_list)))

    # 3. Second pass: compute all season features for 2001-2025
    rows = []
    for d in districts:
        prec, t2m = weather_cache[d]
        for y in YEARS:
            for s in SEASONS:
                rain_clim, temp_clim = clim_stats[(d, s)]
                policy_ban = 1 if y in (2021, 2022) else 0

                # Pre-season window (3 months before planting)
                if s == "Maha":
                    pre_start = date(y, 7, 1)
                    pre_end = date(y, 9, 30)
                    in_start = date(y, 10, 1)
                    in_end = date(y + 1, 3, 31)
                else:  # Yala
                    pre_start = date(y, 1, 1)
                    pre_end = date(y, 3, 31)
                    in_start = date(y, 4, 1)
                    in_end = date(y, 9, 30)

                rain_pre, temp_pre = compute_window_stats(prec, t2m, pre_start, pre_end)
                rain_inseason, temp_inseason = compute_window_stats(prec, t2m, in_start, in_end)

                rows.append({
                    "District": d,
                    "Year": y,
                    "Year_Start": y,
                    "Season": s,
                    "policy_ban": policy_ban,
                    "rain_clim": round(rain_clim, 2),
                    "temp_clim": round(temp_clim, 2),
                    "rain_pre": round(rain_pre, 2) if not np.isnan(rain_pre) else np.nan,
                    "temp_pre": round(temp_pre, 2) if not np.isnan(temp_pre) else np.nan,
                    "ORACLE_ONLY_rain_inseason": round(rain_inseason, 2) if not np.isnan(rain_inseason) else np.nan,
                    "ORACLE_ONLY_temp_inseason": round(temp_inseason, 2) if not np.isnan(temp_inseason) else np.nan,
                })

    df_out = pd.DataFrame(rows)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df_out.to_csv(OUTPUT_FILE, index=False)
    print(f"\nSaved {len(df_out)} rows to {OUTPUT_FILE}")

    # Report missing values
    print("\n--- Per-Column Missingness ---")
    missing_counts = df_out.isna().sum()
    for col, count in missing_counts.items():
        pct = (count / len(df_out)) * 100
        print(f"  {col:<28}: {count:>4} missing ({pct:.1f}%)")

    # Correlation between rain_inseason and rain_pre
    valid = df_out.dropna(subset=["ORACLE_ONLY_rain_inseason", "rain_pre"])
    corr_all = valid["ORACLE_ONLY_rain_inseason"].corr(valid["rain_pre"])
    print(f"\nPearson correlation between ORACLE_ONLY_rain_inseason and rain_pre (n={len(valid)}): {corr_all:.4f}")
    for s in SEASONS:
        v_s = valid[valid["Season"] == s]
        corr_s = v_s["ORACLE_ONLY_rain_inseason"].corr(v_s["rain_pre"])
        print(f"  {s:<5} season correlation (n={len(v_s)}): {corr_s:.4f}")

if __name__ == "__main__":
    main()
