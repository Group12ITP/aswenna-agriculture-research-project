"""
scripts/verify_app_quadrature.py
Directly calls app.simulate for all 80 rows in the larger test set with imputed prices.

NOTE: Replaying past years through the app is not a back-test because the deployed
lookup holds each district's latest wage.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from train_requirements import load
from app import simulate, SimulateRequest

def main():
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    fc = df[df["Year_Start"].between(2018, 2025)].copy()
    cand = fc[
        (fc["Seed_kg_ac"] > 0) &
        (fc["Urea_kg_ac"] > 0) &
        (fc["TSP_kg_ac"] > 0) &
        (fc["MOP_kg_ac"] > 0) &
        (fc["Labour_Cost"] > 0)
    ].copy().reset_index(drop=True)

    price_cols = {
        "Seed": "Seed_Unit_Price",
        "Urea": "Fertilizer_Urea_Price",
        "TSP": "Fertilizer_TSP_Price",
        "MOP": "Fertilizer_MOP_Price"
    }
    year_meds = {
        inp: fc.groupby("Year_Start").apply(lambda g: g.loc[g[col] > 0, col].median()).to_dict()
        for inp, col in price_cols.items()
    }

    for inp, col in price_cols.items():
        cand[f"{inp}_p"] = cand.apply(
            lambda r: year_meds[inp][r["Year_Start"]] if (pd.isna(r[col]) or r[col] <= 0) else r[col],
            axis=1
        )

    cand["obs"] = (
        cand["Seed_kg_ac"] * cand["Seed_p"] +
        cand["Urea_kg_ac"] * cand["Urea_p"] +
        cand["TSP_kg_ac"] * cand["TSP_p"] +
        cand["MOP_kg_ac"] * cand["MOP_p"] +
        cand["Labour_Cost"]
    )

    covs = []
    widths = []
    methods = []
    app_wages = []
    for i, r in cand.iterrows():
        req = SimulateRequest(
            crop="Paddy",
            season=r["Season"],
            district=r["District"],
            irrigation=r["Irrigation_Type"],
            area_acres=1.0,
            year=int(r["Year_Start"]),
            seed_unit_price=r["Seed_p"],
            urea_unit_price=r["Urea_p"],
            tsp_unit_price=r["TSP_p"],
            mop_unit_price=r["MOP_p"]
        )
        res = simulate(req)
        rng = res["pricing"]["expenditure_range_rs"]
        lo = rng["low"]
        hi = rng["high"]
        pt = res["pricing"]["inputs_expenditure_total_rs"]
        cov = (lo <= r["obs"] <= hi)
        covs.append(cov)
        widths.append((hi - lo) / pt * 100)
        methods.append(res["pricing"]["range_method"])
        app_wages.append(res["applied_quantities"]["wage_rate"]["value"])

    cand["cov"] = covs
    cand["width"] = widths
    cand["method"] = methods
    cand["app_wage"] = app_wages

    n_tot = len(cand)
    n_cov = sum(covs)
    print("=" * 80)
    print("DIRECT VERIFICATION VIA app.simulate ON 80-ROW TEST SET")
    print("=" * 80)
    print(f"Overall Coverage:   {n_cov/n_tot*100:.2f}% ({n_cov}/{n_tot})")
    sub_21_25 = cand[cand["Year_Start"].between(2021, 2025)]
    n_2125_tot = len(sub_21_25)
    n_2125_cov = sub_21_25["cov"].sum()
    print(f"2021-2025 Coverage: {n_2125_cov/n_2125_tot*100:.2f}% ({n_2125_cov}/{n_2125_tot})")
    print(f"Median Width:       {cand['width'].median():.2f}% of point")
    print(f"Range method:       {set(methods)}")
    print("\nCoverage per T:")
    for T, grp in cand.groupby("Year_Start"):
        print(f"  T={T}: {grp['cov'].mean()*100:5.1f}% ({grp['cov'].sum():2d}/{len(grp):2d}), width={grp['width'].median():.1f}%")

    print("\nActual vs Deployed-App Wage Comparison for Sample Rows (2018, 2019, 2020, 2024):")
    print(f"  {'Year':<6} {'District':<15} {'Season':<8} {'Irrigation':<12} {'Actual Wage':<14} {'App Wage':<14} {'Difference':<12}")
    for yr in [2018, 2019, 2020, 2024]:
        sub_yr = cand[cand["Year_Start"] == yr]
        if not sub_yr.empty:
            r = sub_yr.iloc[0]
            act_w = r["Wage_rate"]
            app_w = r["app_wage"]
            diff = app_w - act_w
            print(f"  {int(r['Year_Start']):<6} {r['District']:<15} {r['Season']:<8} {r['Irrigation_Type']:<12} Rs. {act_w:<10.1f} Rs. {app_w:<10.1f} +Rs. {diff:<8.1f}")

if __name__ == "__main__":
    main()

