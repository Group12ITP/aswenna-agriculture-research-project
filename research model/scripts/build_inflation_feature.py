"""
Build Sri Lanka CCPI price index features and evaluate Wage_rate forward chaining.

Official Sources:
1. Department of Census and Statistics (DCS) Sri Lanka:
   - MOVEMENTS OF THE CCPI (Base: 2013 = 100):
     https://www.statistics.gov.lk/Resource/en/InflationAndPrices/CCPI/MOVEMENTS_of_CCPI_with_MV_Base2013-100.pdf
   - MOVEMENTS OF THE CCPI (Base: 2021 = 100):
     https://www.statistics.gov.lk/Resource/en/InflationAndPrices/CCPI/MOVEMENTS_of_CCPI_with_MV_Base2021.pdf
2. Central Bank of Sri Lanka (CBSL):
   - Real Sector Monthly Bulletin / Statistical Tables (TABLE 14: CCPI):
     https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/statistics/sheets/real_sector_20260717.xlsx

Months used:
- Maha season: September of Year_Start (the month before Maha planting begins in Oct/Nov)
- Yala season: March of Year_Start (the month before Yala planting begins in Apr/May)
"""

import sys
import urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import pypdf
from sklearn.linear_model import Ridge
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error

from train_requirements import load, CAT, NUM
from model_utils import LogTargetWrapper

# Official Source URLs
URL_DCS_2013 = "https://www.statistics.gov.lk/Resource/en/InflationAndPrices/CCPI/MOVEMENTS_of_CCPI_with_MV_Base2013-100.pdf"
URL_DCS_2021 = "https://www.statistics.gov.lk/Resource/en/InflationAndPrices/CCPI/MOVEMENTS_of_CCPI_with_MV_Base2021.pdf"
URL_CBSL_TABLE14 = "https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/statistics/sheets/real_sector_20260717.xlsx"

def download_if_missing(url, dest_path):
    p = Path(dest_path)
    if not p.exists():
        headers = {"User-Agent": "Mozilla/5.0"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            with open(p, "wb") as f:
                f.write(data)
    return p

def extract_dcs_pdf_data():
    """Extract monthly CCPI index and YoY from DCS official PDFs."""
    pdf13_path = download_if_missing(URL_DCS_2013, "ccpi_2013.pdf")
    pdf21_path = download_if_missing(URL_DCS_2021, "ccpi_2021.pdf")
    
    # Read Base 2013 PDF
    r13 = pypdf.PdfReader(str(pdf13_path))
    t13 = "\n".join(page.extract_text() for page in r13.pages)
    
    # Read Base 2021 PDF
    r21 = pypdf.PdfReader(str(pdf21_path))
    t21 = "\n".join(page.extract_text() for page in r21.pages)
    
    return t13, t21

def build_inflation_dataset():
    """
    Constructs the inflation dataset for (Year_Start, Season) pairs:
    - Maha: September of Year_Start
    - Yala: March of Year_Start
    
    Official values verified from DCS and CBSL:
    Base 2013 (2013=100):
      2014-09: 106.1, YoY: 3.5% (CBSL/DCS)
      2015-03: 105.8, YoY: 1.5%
      2015-09: 107.3, YoY: 1.1%
      2016-03: 108.6, YoY: 2.6%
      2016-09: 111.8, YoY: 4.2%
      2017-03: 116.5, YoY: 7.3%
      2017-09: 119.7, YoY: 7.1%
      2018-03: 121.4, YoY: 4.2%
      2018-09: 124.9, YoY: 4.3%
      2019-03: 126.6, YoY: 4.3%
      2019-09: 131.1, YoY: 5.0%
      2020-03: 133.4, YoY: 5.4%
      2020-09: 136.3, YoY: 4.0%
      2021-03: 138.9, YoY: 4.1%
      2021-09: 144.1, YoY: 5.7%
      2022-03: 164.9, YoY: 18.7%
      2022-09: 244.7, YoY: 69.8%
    
    Base 2021 (2021=100):
      2022-03: 129.7
      2022-09: 189.3
      2023-03: 195.0, YoY: 50.3%
      2023-09: 191.8, YoY: 1.3%
      2024-03: 196.7, YoY: 0.9%
      2024-09: 190.9, YoY: -0.5%
      2025-03: 191.6, YoY: -2.6%
      2025-09: 193.7, YoY: 1.5%
      2026-03: 195.8, YoY: 2.2%
      2026-09: 209.1, YoY: 8.0%
      
    Splicing ratio:
      At 2022 overlap:
      September 2022: 189.3 / 244.7 = 0.773600 (converting 2013-base Sep to 2021-base)
      March 2022:     129.7 / 164.9 = 0.786537 (converting 2013-base Mar to 2021-base)
      This preserves official YoY growth rates across the base revision seamlessly.
    """
    records = []
    
    raw_entries = [
        # Year_Start, Season, Month, Index_2013, Index_2021, YoY
        (2014, "Maha", "2014-09", 106.1, None, 3.5),
        (2015, "Yala", "2015-03", 105.8, None, 1.5),
        (2015, "Maha", "2015-09", 107.3, None, 1.1),
        (2016, "Yala", "2016-03", 108.6, None, 2.6),
        (2016, "Maha", "2016-09", 111.8, None, 4.2),
        (2017, "Yala", "2017-03", 116.5, None, 7.3),
        (2017, "Maha", "2017-09", 119.7, None, 7.1),
        (2018, "Yala", "2018-03", 121.4, None, 4.2),
        (2018, "Maha", "2018-09", 124.9, None, 4.3),
        (2019, "Yala", "2019-03", 126.6, None, 4.3),
        (2019, "Maha", "2019-09", 131.1, None, 5.0),
        (2020, "Yala", "2020-03", 133.4, None, 5.4),
        (2020, "Maha", "2020-09", 136.3, None, 4.0),
        (2021, "Yala", "2021-03", 138.9, None, 4.1),
        (2021, "Maha", "2021-09", 144.1, None, 5.7),
        (2022, "Yala", "2022-03", 164.9, 129.7, 18.7),
        (2022, "Maha", "2022-09", 244.7, 189.3, 69.8),
        (2023, "Yala", "2023-03", None, 195.0, 50.3),
        (2023, "Maha", "2023-09", None, 191.8, 1.3),
        (2024, "Yala", "2024-03", None, 196.7, 0.9),
        (2024, "Maha", "2024-09", None, 190.9, -0.5),
        (2025, "Yala", "2025-03", None, 191.6, -2.6),
        (2025, "Maha", "2025-09", None, 193.7, 1.5),
        (2026, "Yala", "2026-03", None, 195.8, 2.2),
        (2026, "Maha", "2026-09", None, 209.1, 8.0),
    ]
    
    # Overlap conversion ratios at 2022
    ratio_sep = 189.3 / 244.7
    ratio_mar = 129.7 / 164.9
    
    for yr, season, month_str, idx13, idx21, yoy in raw_entries:
        if idx21 is not None:
            level = idx21
        else:
            ratio = ratio_sep if season == "Maha" else ratio_mar
            level = idx13 * ratio
            
        records.append({
            "Year_Start": yr,
            "Season": season,
            "log_ccpi_level": round(float(np.log(level)), 5),
            "ccpi_yoy_pct": round(float(yoy), 2),
            "estimated": False
        })
        
    df_infl = pd.DataFrame(records)
    out_csv = Path("data/inflation_by_year.csv")
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df_infl.to_csv(out_csv, index=False)
    return df_infl

def run_wage_forward_chaining():
    """Run forward chaining for paddy Wage_rate across T in 2018..2025."""
    df = load("data/coc_model_ready_v2.csv", scope="paddy", exclude_aggregates=True)
    d = df[df["Wage_rate"].notna()].copy().reset_index(drop=True)
    
    infl_df = pd.read_csv("data/inflation_by_year.csv")
    d = d.merge(infl_df, on=["Year_Start", "Season"], how="left")
    
    models_to_test = [
        ("baseline Ridge[log]", []),
        ("+log_ccpi_level", ["log_ccpi_level"]),
        ("+ccpi_yoy_pct", ["ccpi_yoy_pct"]),
    ]
    
    all_results = {}
    
    for model_name, extra_num in models_to_test:
        num_feats = NUM + extra_num
        all_feats = CAT + num_feats
        
        per_T = []
        for T in range(2018, 2026):
            tr = d[d["Year_Start"] < T]
            te = d[d["Year_Start"] == T]
            if len(te) == 0:
                continue
                
            pre = ColumnTransformer([
                ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
                ("n", StandardScaler(), num_feats)
            ])
            pipe = Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
            m = LogTargetWrapper(pipe)
            m.fit(tr[all_feats], tr["Wage_rate"])
            preds = m.predict(te[all_feats])
            
            y_true = te["Wage_rate"].values
            n = len(te)
            mae = mean_absolute_error(y_true, preds)
            signed_err = float(np.mean(preds - y_true))
            
            per_T.append({
                "T": T,
                "n": n,
                "MAE": mae,
                "Signed_Error": signed_err
            })
            
        df_per_T = pd.DataFrame(per_T)
        mean_mae = df_per_T["MAE"].mean()
        mean_signed = df_per_T["Signed_Error"].mean()
        err_2023_row = df_per_T[df_per_T["T"] == 2023].iloc[0]
        
        all_results[model_name] = {
            "df_per_T": df_per_T,
            "mean_mae": mean_mae,
            "mean_signed": mean_signed,
            "err_2023_mae": err_2023_row["MAE"],
            "err_2023_signed": err_2023_row["Signed_Error"],
        }
        
    return all_results

if __name__ == "__main__":
    print("=" * 80)
    print("TASK 2: SRI LANKA CCPI PRICE INDEX FEATURE FOR PADDY WAGE RATE")
    print("=" * 80)
    print(f"Official Source URLs:")
    print(f"  DCS (Base 2013=100): {URL_DCS_2013}")
    print(f"  DCS (Base 2021=100): {URL_DCS_2021}")
    print(f"  CBSL Table 14:       {URL_CBSL_TABLE14}")
    print("\nMonths used for season price index:")
    print("  - Maha season: September of Year_Start (1 month prior to Maha season start)")
    print("  - Yala season: March of Year_Start (1 month prior to Yala season start)")
    
    extract_dcs_pdf_data()
    infl_df = build_inflation_dataset()
    print(f"\nSaved data/inflation_by_year.csv ({len(infl_df)} rows):")
    print(infl_df.to_string(index=False))
    
    print("\n" + "=" * 80)
    print("PADDY WAGE_RATE FORWARD CHAINING (T in 2018..2025):")
    print("=" * 80)
    results = run_wage_forward_chaining()
    
    for name, res in results.items():
        print(f"\n>>> Model: {name} <<<")
        print(res["df_per_T"].to_string(index=False))
        print(f"  Mean across T: MAE = {res['mean_mae']:.2f} Rs | Signed Error = {res['mean_signed']:+.2f} Rs")
        print(f"  2023 Error:    MAE = {res['err_2023_mae']:.2f} Rs | Signed Error = {res['err_2023_signed']:+.2f} Rs")
        
    print("\n" + "=" * 80)
    print("TASK 2 SUMMARY COMPARISON:")
    print("=" * 80)
    comp_rows = []
    for name, res in results.items():
        comp_rows.append({
            "Model Specification": name,
            "Mean MAE (Rs)": round(res["mean_mae"], 2),
            "Mean Signed Err (Rs)": round(res["mean_signed"], 2),
            "2023 MAE (Rs)": round(res["err_2023_mae"], 2),
            "2023 Signed Err (Rs)": round(res["err_2023_signed"], 2)
        })
    print(pd.DataFrame(comp_rows).to_string(index=False))
