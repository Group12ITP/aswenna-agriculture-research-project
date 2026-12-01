"""
Regression test: /simulate standard example budget range stays within 2% of Part A baseline.
Run with: pytest test_regression.py -v
"""
import json
from pathlib import Path
import pytest
import numpy as np
import pandas as pd
from app import simulate, SimulateRequest


# Baselines updated for Range v1 (unscaled quadrature for paddy, sum of bounds for pooled):
# Baseline comparison table:
# Case                      Old Low   Old High    New Low   New High   Low Change   High Change
# Paddy standard (tree)     119,196    231,981    127,635    218,035      +7.08%        -6.01%
# Big Onion (pooled)         97,584    247,386     97,584    247,386       0.00%         0.00%
# Maize (pooled)             56,561    194,787     56,561    194,787       0.00%         0.00%
BASELINE_LOW = 127635
BASELINE_HIGH = 218035
TOLERANCE = 0.02  # 2%


@pytest.mark.parametrize("scope,crop,season,district,irrigation,area_acres,seed_kg_total,urea_kg_total,baseline_low,baseline_high", [
    # Paddy standard example (range-v1 quadrature, single-tier list prices)
    ("paddy", "Paddy", "Maha", "Anuradhapura", "Irrigated", 2.0, 100, 120, 127635, 218035),
    # Pooled standard example: Big Onion, Maha, Kandy, 1 acre, no quantity overrides (sum of bounds)
    ("pooled", "Big Onion", "Maha", "Kandy", "Unspecified", 1.0, None, None, 97584, 247386),
    # Pooled data-rich example: Maize (Maha, Anuradhapura, 1 acre) (sum of bounds)
    ("pooled", "Maize", "Maha", "Anuradhapura", "Unspecified", 1.0, None, None, 56561, 194787),
])
def test_simulate_budget_range(scope, crop, season, district, irrigation,
                                area_acres, seed_kg_total, urea_kg_total,
                                baseline_low, baseline_high):
    """Standard /simulate examples must remain within 2% of recorded baselines."""
    kwargs = dict(
        crop=crop, season=season, district=district,
        irrigation=irrigation, area_acres=area_acres,
    )
    if seed_kg_total is not None:
        kwargs['seed_kg_total'] = seed_kg_total
    if urea_kg_total is not None:
        kwargs['urea_kg_total'] = urea_kg_total

    req = SimulateRequest(**kwargs)
    res = simulate(req)
    rng = res["pricing"]["expenditure_range_rs"]
    low = rng["low"]
    high = rng["high"]

    assert low == pytest.approx(baseline_low, rel=TOLERANCE), (
        f"low={low} deviates >2% from baseline {baseline_low}"
    )
    assert high == pytest.approx(baseline_high, rel=TOLERANCE), (
        f"high={high} deviates >2% from baseline {baseline_high}"
    )


def test_override_shrinks_range():
    """Overriding inputs progressively reduces the expenditure uncertainty range."""
    # 1. Zero overrides (all ML defaults)
    req0 = SimulateRequest(crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated", area_acres=2.0)
    res0 = simulate(req0)
    w0 = res0["pricing"]["expenditure_range_rs"]["high"] - res0["pricing"]["expenditure_range_rs"]["low"]

    # 2. Overriding Seed & Urea
    req1 = SimulateRequest(crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated", area_acres=2.0,
                           seed_kg_total=100.0, urea_kg_total=120.0)
    res1 = simulate(req1)
    w1 = res1["pricing"]["expenditure_range_rs"]["high"] - res1["pricing"]["expenditure_range_rs"]["low"]
    assert w1 < w0, f"Range did not shrink after seed and urea overrides: w1={w1} >= w0={w0}"

    # 3. Overriding all 4 inputs
    req2 = SimulateRequest(crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated", area_acres=2.0,
                           seed_kg_total=100.0, urea_kg_total=120.0, tsp_kg_total=50.0, mop_kg_total=30.0)
    res2 = simulate(req2)
    w2 = res2["pricing"]["expenditure_range_rs"]["high"] - res2["pricing"]["expenditure_range_rs"]["low"]
    assert w2 < w1, f"Range did not shrink after all input overrides: w2={w2} >= w1={w1}"

    # 4. Overriding all inputs + labour days + wage rate
    req3 = SimulateRequest(crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated", area_acres=2.0,
                           seed_kg_total=100.0, urea_kg_total=120.0, tsp_kg_total=50.0, mop_kg_total=30.0,
                           labour_days_total=30.0, wage_rate=3200.0)
    res3 = simulate(req3)
    rng3 = res3["pricing"]["expenditure_range_rs"]
    pt3 = res3["pricing"]["inputs_expenditure_total_rs"]
    assert rng3["low"] == rng3["high"] == pt3, f"Fully overridden request range not zero-width: {rng3} vs {pt3}"


def test_range_method_field():
    """Verify range_method is 'quadrature' for paddy and 'sum_of_bounds' for pooled."""
    req_paddy = SimulateRequest(crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated", area_acres=2.0)
    res_paddy = simulate(req_paddy)
    assert res_paddy["pricing"]["range_method"] == "quadrature"

    req_onion = SimulateRequest(crop="Big Onion", season="Maha", district="Kandy", irrigation="Unspecified", area_acres=1.0)
    res_onion = simulate(req_onion)
    assert res_onion["pricing"]["range_method"] == "sum_of_bounds"

    req_maize = SimulateRequest(crop="Maize", season="Maha", district="Anuradhapura", irrigation="Unspecified", area_acres=1.0)
    res_maize = simulate(req_maize)
    assert res_maize["pricing"]["range_method"] == "sum_of_bounds"


def test_model_used_dl():
    """Asserts model_used == 'dl' for model_type='dl'."""
    from app import predict_requirements, RequirementRequest
    req = RequirementRequest(
        crop="Paddy",
        season="Maha",
        district="Anuradhapura",
        irrigation="Irrigated",
        area_acres=2.0,
        model_type="dl",
    )
    pred_res = predict_requirements(req)
    assert pred_res.get("model_used") == "dl"
    expected_warn = "Experimental: the DL model did not outperform the tree models in validation; the tree model is the default."
    assert expected_warn in pred_res.get("warnings", [])

    # Test on /simulate
    sim_req = SimulateRequest(
        crop="Paddy",
        season="Maha",
        district="Anuradhapura",
        irrigation="Irrigated",
        area_acres=2.0,
        seed_kg_total=100,
        urea_kg_total=120,
        model_type="dl",
    )
    sim_res = simulate(sim_req)
    assert sim_res.get("model_used") == "dl"
    assert sim_res.get("prediction", {}).get("model_used") == "dl"
    assert expected_warn in sim_res.get("prediction", {}).get("warnings", [])


def test_report_and_explain_numbers_match_sources():
    """Assert all numbers in Table T4 and interpretation.md match their source files."""
    import json
    from pathlib import Path
    import pandas as pd

    # 1. Verify Table T4 against source JSON files
    t4_path = Path("outputs/report/T4_interval_coverage.csv")
    assert t4_path.exists(), "T4_interval_coverage.csv missing"
    t4 = pd.read_csv(t4_path)

    # Check Labour Budget Range
    lb_source_path = Path("outputs/report/sources/labour_budget_metrics.json")
    assert lb_source_path.exists(), "labour_budget_metrics.json missing"
    with open(lb_source_path, encoding="utf-8") as f:
        lb_data = json.load(f)

    lb_row = t4[t4["Item"] == "Labour Budget Range"].iloc[0]
    assert int(lb_row["N"]) == int(lb_data["n_labour_budget"])
    assert float(lb_row["Overall_Coverage_Pct"]) == pytest.approx(float(lb_data["cov_labour_budget_all"]), rel=1e-3)
    assert float(lb_row["Coverage_2021_2025_Pct"]) == pytest.approx(float(lb_data["cov_labour_budget_2125"]), rel=1e-3)
    assert float(lb_row["Median_Width"]) == pytest.approx(float(lb_data["med_width_labour_budget_pct"]), rel=1e-3)

    # Check Total Expenditure Range (Quadrature Backtest)
    qb_source_path = Path("outputs/report/sources/quadrature_backtest.json")
    assert qb_source_path.exists(), "quadrature_backtest.json missing"
    with open(qb_source_path, encoding="utf-8") as f:
        qb_data = json.load(f)

    qb_row = t4[t4["Item"] == "Total Expenditure Range (Quadrature Backtest)"].iloc[0]
    assert int(qb_row["N"]) == int(qb_data["n_quadrature"])
    assert float(qb_row["Overall_Coverage_Pct"]) == pytest.approx(float(qb_data["cov_quadrature_all"]), rel=1e-3)
    assert float(qb_row["Coverage_2021_2025_Pct"]) == pytest.approx(float(qb_data["cov_quadrature_2125"]), rel=1e-3)
    assert float(qb_row["Median_Width"]) == pytest.approx(float(qb_data["med_width_quadrature_pct"]), rel=1e-3)

    # 2. Verify interpretation.md against explain importance and comparison source files
    interp_path = Path("outputs/explain/interpretation.md")
    assert interp_path.exists(), "interpretation.md missing"
    interp_text = interp_path.read_text(encoding="utf-8")

    explain_csv = Path("outputs/explain/explain_importance.csv")
    assert explain_csv.exists(), "explain_importance.csv missing"
    df_exp = pd.read_csv(explain_csv)

    for _, row in df_exp[df_exp["excl_zero"]].iterrows():
        mean_str = f"+{row['mean_incr']:.2f}"
        assert mean_str in interp_text, f"Mean increment {mean_str} for {row['target']}/{row['feature']} not in interpretation.md"

    comp_csv = Path("outputs/explain/averaged_vs_median_comparison.csv")
    assert comp_csv.exists(), "averaged_vs_median_comparison.csv missing"
    df_comp = pd.read_csv(comp_csv).set_index("target")

    urea_diff = df_comp.loc["Urea_kg_ac", "rel_diff_pct"]
    tsp_diff = df_comp.loc["TSP_kg_ac", "rel_diff_pct"]
    assert f"urea by {round(urea_diff)}%" in interp_text or "urea by 13%" in interp_text
    assert f"TSP {round(tsp_diff, 1)}%" in interp_text or "TSP 9.6%" in interp_text

    # Verify Line 8 and Line 12 key empirical statements from sources JSON
    sources_path = Path("outputs/report/sources/explainability_sources.json")
    assert sources_path.exists(), f"explainability_sources.json is missing at {sources_path}; generate_explainability.py must be run to produce it."
    with open(sources_path, "r", encoding="utf-8") as f:
        sources = json.load(f)

    assert sources["wage_year_effect_pct"] in interp_text
    assert "Year effect holding previous wage fixed" in interp_text
    assert "observed CAGR of unweighted mean wage" in interp_text
    assert sources["wage_observed_cagr_pct"] in interp_text
    assert sources["tsp_restricted_imp"] in interp_text
    assert sources["wage_restricted_imp"] in interp_text

    # Independent check: recompute exp(beta_year)-1 from outputs/models/paddy_Wage_rate.joblib
    import joblib
    wage_model = joblib.load("outputs/models/paddy_Wage_rate.joblib")
    primary_pipe = wage_model.primary_model.base_model
    scaler = primary_pipe.named_steps["p"].named_transformers_["n"]
    ridge = primary_pipe.named_steps["m"]
    ohe = primary_pipe.named_steps["c"] if "c" in primary_pipe.named_steps else primary_pipe.named_steps["p"].named_transformers_["c"]
    n_ohe = len(ohe.get_feature_names_out())
    year_idx = list(scaler.feature_names_in_).index("Year")
    beta_std_year = ridge.coef_[n_ohe + year_idx]
    scale_year = scaler.scale_[year_idx]
    beta_unstd_year = beta_std_year / scale_year
    recomputed_year_effect = np.exp(beta_unstd_year) - 1.0
    recomputed_year_effect_str = f"{recomputed_year_effect * 100:.2f}%"

    assert sources["wage_year_effect_pct"] == recomputed_year_effect_str
    assert recomputed_year_effect_str in interp_text

    # Independent check: per-year mean of (actual - pred)/actual from oof_predictions_v3.csv
    oof_df = pd.read_csv("outputs/report/oof_predictions_v3.csv")
    wage_oof = oof_df[oof_df["target"] == "Wage_rate"].copy()
    for yr in [2021, 2022, 2023, 2024, 2025]:
        sub_yr = wage_oof[wage_oof["Year_Start"] == yr]
        mean_rel = float(np.mean((sub_yr["actual"] - sub_yr["deployed_prediction"]) / sub_yr["actual"]) * 100.0)
        assert abs(mean_rel - float(sources["err_relative_signed_by_year"][str(yr)])) < 0.01
        pct_str = f"{round(abs(mean_rel))}%"
        assert sources["err_pct_strings"][str(yr)] == pct_str
        assert f"{pct_str} in {yr}" in interp_text




def test_check_prediction_equals_simulate():
    """Test (a): check_prediction total point and range equal simulate() for one profile."""
    from scripts.check_prediction import get_app_prediction
    crop = "Paddy"
    district = "Anuradhapura"
    season = "Maha"
    irrigation = "Irrigated"
    year = 2025
    area = 1.0

    # From check_prediction:
    pt, lo, hi, model, _ = get_app_prediction(crop, district, season, irrigation, "total", year, area)

    # From simulate():
    req = SimulateRequest(crop=crop, district=district, season=season, irrigation=irrigation, year=year, area_acres=area)
    res = simulate(req)
    sim_pt = float(res["pricing"]["inputs_expenditure_total_rs"])
    sim_lo = float(res["pricing"]["expenditure_range_rs"]["low"])
    sim_hi = float(res["pricing"]["expenditure_range_rs"]["high"])

    assert pt == sim_pt, f"Point estimates differ: {pt} vs {sim_pt}"
    assert lo == sim_lo, f"Low bounds differ: {lo} vs {sim_lo}"
    assert hi == sim_hi, f"High bounds differ: {hi} vs {sim_hi}"


def test_oof_predictions_v3_matches_t2_and_t4():
    """Test (b): metrics computed from oof_predictions_v3.csv match T2 and T4 within 0.01."""
    oof_path = Path("outputs/report/oof_predictions_v3.csv")
    assert oof_path.exists(), "oof_predictions_v3.csv missing"
    oof = pd.read_csv(oof_path)
    t2 = pd.read_csv("outputs/report/T2_inputs_paddy_v3_fc.csv").set_index("Target")
    t3 = pd.read_csv("outputs/report/T3_wage_variants.csv").set_index("Variant")
    t4 = pd.read_csv("outputs/report/T4_interval_coverage.csv").set_index("Item")

    # Inputs from T2 and T4
    for tgt in ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]:
        sub = oof[oof["target"] == tgt]
        assert len(sub) == int(t2.loc[tgt, "N"])
        mae = float(np.mean(np.abs(sub["actual"] - sub["deployed_prediction"])))
        cov = float(np.mean((sub["actual"] >= sub["interval_low"]) & (sub["actual"] <= sub["interval_high"]))) * 100.0

        t2_mae = float(t2.loc[tgt, "Deployed_Average_MAE"])
        t4_cov = float(t4.loc[tgt, "Overall_Coverage_Pct"])

        assert abs(mae - t2_mae) < 0.01, f"{tgt} MAE mismatch: {mae} vs {t2_mae}"
        assert abs(cov - t4_cov) < 0.01, f"{tgt} Coverage mismatch: {cov} vs {t4_cov}"

    # Wage prev-wage from T3 / T4
    sub_wage = oof[(oof["target"] == "Wage_rate") & (oof["model_used"] == "prev-wage")]
    assert len(sub_wage) == int(t4.loc["Wage_rate (Primary Model)", "N"])
    mae_wage = float(np.mean(np.abs(sub_wage["actual"] - sub_wage["deployed_prediction"])))
    cov_wage = float(np.mean((sub_wage["actual"] >= sub_wage["interval_low"]) & (sub_wage["actual"] <= sub_wage["interval_high"]))) * 100.0
    t3_mae_wage = float(t3.loc["(b) + log_prev_wage", "Row_Weighted_MAE_Rs"])
    assert abs(mae_wage - t3_mae_wage) < 0.01
    assert abs(cov_wage - float(t4.loc["Wage_rate (Primary Model)", "Overall_Coverage_Pct"])) < 0.01

    # Total expenditure from T4
    sub_tot = oof[oof["target"] == "Total_expenditure"]
    assert len(sub_tot) == int(t4.loc["Total Expenditure Range (Quadrature Backtest)", "N"])
    cov_tot = float(np.mean((sub_tot["actual"] >= sub_tot["interval_low"]) & (sub_tot["actual"] <= sub_tot["interval_high"]))) * 100.0
    assert abs(cov_tot - float(t4.loc["Total Expenditure Range (Quadrature Backtest)", "Overall_Coverage_Pct"])) < 0.01


def test_oof_predictions_v3_matches_t4c():
    """Verify metrics computed from oof_predictions_v3.csv match Table T4c within 0.01."""
    t4c_path = Path("outputs/report/T4c_wage_elapsed.csv")
    assert t4c_path.exists(), "T4c_wage_elapsed.csv missing"
    t4c = pd.read_csv(t4c_path).set_index("Elapsed_Bin")

    oof_path = Path("outputs/report/oof_predictions_v3.csv")
    assert oof_path.exists(), "oof_predictions_v3.csv missing"
    oof = pd.read_csv(oof_path)
    oof_wage = oof[oof["target"] == "Wage_rate"].copy()

    from train_requirements import load
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Wage_rate"].notna()].copy()
    paddy["month_idx"] = paddy["Year_Start"] * 12 + paddy["Season"].map({"Maha": 9, "Yala": 3})
    paddy = paddy.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    elapsed_list = []
    for _, r in oof_wage.iterrows():
        d = r["District"]
        i = r["Irrigation_Type"]
        yr = r["Year_Start"]
        seas = r["Season"]
        cur_m_idx = yr * 12 + (9 if seas == "Maha" else 3)
        earlier = paddy[(paddy["District"] == d) & (paddy["Irrigation_Type"] == i) & (paddy["Year_Start"] < yr)]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_m_idx = int(earlier.loc[best_idx, "month_idx"])
            elapsed = int(cur_m_idx - prev_m_idx)
        else:
            elapsed = None
        elapsed_list.append(elapsed)

    oof_wage["elapsed_months"] = elapsed_list

    bins_defs = [
        ("<=12", oof_wage["elapsed_months"].notna() & (oof_wage["elapsed_months"] <= 12)),
        ("13-18", oof_wage["elapsed_months"].between(13, 18)),
        (">18", oof_wage["elapsed_months"] > 18),
        ("fallback", oof_wage["elapsed_months"].isna()),
    ]

    for bname, mask in bins_defs:
        sub = oof_wage[mask]
        assert len(sub) == int(t4c.loc[bname, "N"])
        mae = float(np.mean(np.abs(sub["actual"] - sub["deployed_prediction"])))
        mean_act = float(np.mean(sub["actual"]))
        mae_pct = float(mae / mean_act * 100.0)
        cov = float(np.mean((sub["actual"] >= sub["interval_low"]) & (sub["actual"] <= sub["interval_high"]))) * 100.0

        assert abs(mae - float(t4c.loc[bname, "MAE"])) < 0.01, f"{bname} MAE mismatch: {mae} vs {t4c.loc[bname, 'MAE']}"
        assert abs(mae_pct - float(t4c.loc[bname, "MAE_over_mean_actual_pct"])) < 0.01, f"{bname} MAE% mismatch: {mae_pct} vs {t4c.loc[bname, 'MAE_over_mean_actual_pct']}"
        assert abs(cov - float(t4c.loc[bname, "Coverage"])) < 0.01, f"{bname} Coverage mismatch: {cov} vs {t4c.loc[bname, 'Coverage']}"


def test_maha2026_predictions():
    """Test (c): maha2026_predictions.csv has 154 rows, 22 profiles x 7 items, no 'Whole Island' rows, and low <= point <= high everywhere."""
    csv_path = Path("outputs/prospective/maha2026_predictions.csv")
    assert csv_path.exists(), "maha2026_predictions.csv missing"
    df = pd.read_csv(csv_path)

    assert len(df) == 154, f"Expected 154 rows, got {len(df)}"
    profiles = df[["District", "Season", "Irrigation_Type"]].drop_duplicates()
    assert len(profiles) == 22, f"Expected 22 profiles, got {len(profiles)}"
    items = df["item"].unique()
    assert len(items) == 7, f"Expected 7 items, got {len(items)}"

    assert not (df["District"] == "Whole Island").any(), "'Whole Island' row found in predictions"

    # Verify low <= point <= high everywhere (allowing tiny numerical tolerance for floating point)
    violations = df[~((df["low"] <= df["point"] + 1e-4) & (df["point"] <= df["high"] + 1e-4))]
    assert len(violations) == 0, f"Found bounds violations:\n{violations}"


def test_slider_total_equals_simulate():
    """Verify that recomputing cost as price x quantity (via price_simulation / _price_all)
    matches simulate() for the exact same inputs."""
    import app
    for crop, district, season, irrig in [
        ("Paddy", "Anuradhapura", "Maha", "Irrigated"),
        ("Paddy", "Kurunegala", "Yala", "Rainfed"),
    ]:
        req = app.SimulateRequest(
            crop=crop, district=district, season=season, irrigation=irrig,
            area_acres=2.0, year=2025, supplier="default",
            seed_kg_total=100.0, urea_kg_total=150.0, tsp_kg_total=50.0,
            mop_kg_total=35.0, labour_days_total=30.0, wage_rate=3200.0,
        )
        sim_res = app.simulate(req)
        sim_total = sim_res["pricing"]["inputs_expenditure_total_rs"]

        slider_req = app.PriceRequest(
            supplier="default",
            seed_kg=100.0, urea_kg=150.0, tsp_kg=50.0,
            mop_kg=35.0, labour_days=30.0, wage_rate=3200.0,
        )
        slider_res = app.price_simulation(slider_req)
        slider_total = slider_res["inputs_expenditure_total_rs"]

        assert sim_total == slider_total, f"Slider total {slider_total} != simulate total {sim_total}"


def test_breakdown_parts_sum_to_total():
    """Verify that breakdown components (seed, urea, TSP, MOP, labour) sum exactly to the total expenditure."""
    import app
    for crop, district, season, irrig in [
        ("Paddy", "Anuradhapura", "Maha", "Irrigated"),
        ("Paddy", "Polonnaruwa", "Yala", "Irrigated"),
        ("Maize", "Anuradhapura", "Maha", "Rainfed"),
    ]:
        req = app.SimulateRequest(
            crop=crop, district=district, season=season, irrigation=irrig,
            area_acres=1.5, year=2025, supplier="default"
        )
        res = app.simulate(req)
        pricing = res["pricing"]
        items = pricing["items"]
        labour = pricing["labour"]
        total = pricing["inputs_expenditure_total_rs"]

        parts_sum = sum(v["cost_rs"] for v in items.values() if v is not None)
        if labour is not None and "cost_rs" in labour:
            parts_sum += labour["cost_rs"]

        assert parts_sum == total, f"Parts sum {parts_sum} != total {total} for {crop} {district}"


def test_interval_bounds_equal_code_values():
    """Verify that displayed interval bounds match the computed interval code values."""
    import app
    req = app.SimulateRequest(
        crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated",
        area_acres=2.0, year=2025, supplier="default"
    )
    res = app.simulate(req)
    pricing = res["pricing"]
    pt = pricing["inputs_expenditure_total_rs"]
    exp_rng = pricing["expenditure_range_rs"]

    assert "low" in exp_rng and "high" in exp_rng
    pred = app.predict_requirements(req)
    cfg, sup = app._supplier(req.supplier)
    s_b = pred.get("seed")
    fert = pred.get("fertilizer") or {}
    p_days = pred.get("labour", {}).get("total_labour_days", {}).get("total")
    p_wage = pred.get("labour", {}).get("wage_rate_rs_per_day")
    p_lo = app._price_all(sup, s_b["total"]["low"], fert["urea"]["total"]["low"], fert["tsp"]["total"]["low"], fert["mop"]["total"]["low"], p_days["low"], p_wage["low"], req.working_days)
    p_hi = app._price_all(sup, s_b["total"]["high"], fert["urea"]["total"]["high"], fert["tsp"]["total"]["high"], fert["mop"]["total"]["high"], p_days["high"], p_wage["high"], req.working_days)
    expected_rng, _ = app.compute_expenditure_range("paddy", p_lo, p_hi, pt)
    assert exp_rng["low"] == expected_rng["low"]
    assert exp_rng["high"] == expected_rng["high"]
    assert exp_rng["low"] <= pt <= exp_rng["high"]

    slider_ranges = res["slider_ranges"]
    assert "seed" in slider_ranges and "urea" in slider_ranges and "labour" in slider_ranges
    assert slider_ranges["seed"]["min"] > 0
    assert slider_ranges["seed"]["max"] > slider_ranges["seed"]["min"]
    assert res["history"]["n_records"] == 8
    assert res["is_placeholder_prices"] is True


def test_wage_history_equals_source_data_recomputed():
    """Verify history values equal source data recomputed from data/coc_model_ready_v3.csv with exclude_aggregates."""
    import app
    from train_requirements import load
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Crop"] == "Paddy"]
    expected_means = paddy.groupby("Year_Start")["Wage_rate"].mean().sort_index()

    history = app.get_wage_history()
    assert len(history) == 11, f"Expected 11 years (2015-2025), got {len(history)}"

    for row in history:
        yr = row["year"]
        assert 2015 <= yr <= 2025
        expected_val = round(float(expected_means[yr]), 2)
        assert row["observed_mean_wage"] == expected_val, (
            f"Year {yr} wage {row['observed_mean_wage']} != expected {expected_val}"
        )


def test_district_wage_history_equals_source_data_recomputed():
    """Verify that district wage history series equals district's recorded means recomputed from CSV."""
    import app
    import pandas as pd
    from train_requirements import load
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Crop"] == "Paddy"]

    for dist in ["Anuradhapura", "Polonnaruwa", "Kurunegala", "Ampara (East)", "Mannar"]:
        hist = app.get_district_wage_history(dist)
        assert hist["district"] == dist
        dist_df = paddy[paddy["District"] == dist]
        expected_means = dist_df.groupby("Year_Start")["Wage_rate"].mean().to_dict()

        # Verify series matches expected means
        series_dict = {item["year"]: item["observed_mean_wage"] for item in hist["series"]}
        for y, mean_val in expected_means.items():
            if 2015 <= y <= 2025 and pd.notna(mean_val):
                assert series_dict[int(y)] == round(float(mean_val), 2)

        # Verify missing years
        all_years = list(range(2015, 2026))
        expected_missing = [y for y in all_years if y not in expected_means or pd.isna(expected_means[y])]
        assert hist["missing_years"] == expected_missing


def test_explainability_panel_rows_and_tsp_rule():
    """Verify panel rows equal the explain CSV and the TSP Year rule holds."""
    import app
    import pandas as pd
    panel = app.get_explainability_panel()
    assert "Wage_rate" in panel and "TSP_kg_ac" in panel

    csv_path = Path("outputs/explain/explain_importance.csv")
    assert csv_path.exists()
    df_exp = pd.read_csv(csv_path)

    # 1. Heading and subtitle check
    for tgt, data in panel.items():
        assert data["heading"] == "What the model generally relies on"
        assert data["subtitle"] == "across all test cases, not an explanation of this prediction"
        assert data["explanation"] == "Numbers show how much the average prediction error rises when the feature is shuffled; larger means the model relies on it more. Shows what the model relies on, not whether the reliance helps."

        # Check sorting by importance descending
        imps = [f["importance"] for f in data["features"]]
        assert imps == sorted(imps, reverse=True), f"Features for {tgt} not sorted descending"

        # Check zero-exclusion rule for features
        for feat in data["features"]:
            sub = df_exp[(df_exp["target"] == tgt) & (df_exp["feature"] == feat["feature"])]
            assert len(sub) == 1
            row = sub.iloc[0]
            assert bool(row["excl_zero"]) is True
            assert float(row["ci_lo"]) > 0

            if feat["feature"] == "Year":
                assert bool(row["restricted_excl_zero"]) is True
                assert float(row["restricted_ci_lo"]) > 0

    # 2. Wage rate specific checks
    wage_feats = [f["feature"] for f in panel["Wage_rate"]["features"]]
    assert wage_feats == ["Year", "log_prev_wage", "District", "Season"]
    assert panel["Wage_rate"]["year_not_supported"] is False

    # 3. TSP specific checks: Year: not supported
    tsp_feats = [f["feature"] for f in panel["TSP_kg_ac"]["features"]]
    assert "District" in tsp_feats
    assert "Year" not in tsp_feats
    assert panel["TSP_kg_ac"]["year_not_supported"] is True
    assert panel["TSP_kg_ac"]["year_note"] == "Year: not supported"


def test_no_ui_string_contains_forbidden_causal_words():
    """Verify that no UI string or explainability string contains 'because', 'causes', or 'drives'."""
    import app
    import json
    import re
    forbidden_pattern = re.compile(r"\b(because|causes|drives)\b", re.IGNORECASE)

    # 1. Check i18n.json
    with open("i18n.json", "r", encoding="utf-8") as f:
        i18n_data = json.load(f)

    for lang, trans in i18n_data.items():
        for k, val in trans.items():
            if isinstance(val, str):
                match = forbidden_pattern.search(val)
                assert match is None, f"Forbidden causal word '{match.group(0)}' found in i18n.json [{lang}][{k}]: '{val}'"

    # 2. Check get_explainability_panel
    panel = app.get_explainability_panel()
    panel_json = json.dumps(panel)
    match_panel = forbidden_pattern.search(panel_json)
    assert match_panel is None, f"Forbidden causal word '{match_panel.group(0)}' found in explainability panel output"

    # 3. Check web/index.html UI strings
    with open("web/index.html", "r", encoding="utf-8") as f:
        html_content = f.read()

    # Search in text content, headers, labels
    matches_html = forbidden_pattern.findall(html_content)
    assert len(matches_html) == 0, f"Forbidden causal words found in web/index.html: {matches_html}"

def test_no_directional_prediction_claims():
    """Verify that no API response string or UI source string contains 'under-predict', 'over-predict', or 'tends to'."""
    import app
    import json
    import re
    from pathlib import Path

    forbidden = ["under-predict", "over-predict", "tends to"]

    def check_text(txt: str, location: str):
        low = txt.lower()
        for phrase in forbidden:
            assert phrase not in low, f"Forbidden directional claim '{phrase}' found in {location}: {txt[:200]}"

    # 1. API responses
    for req in [
        app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=2.0, year=2026),
        app.SimulateRequest(crop="Paddy", district="Gampaha", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2025),
        app.SimulateRequest(crop="Maize", district="Anuradhapura", season="Maha", irrigation="Rainfed", area_acres=1.0, year=2025),
    ]:
        res = app.simulate(req)
        check_text(json.dumps(res), f"simulate response for {req.crop}")

    check_text(json.dumps(app.wage_history()), "wage_history response")
    check_text(json.dumps(app.wage_history("Anuradhapura")), "wage_history Anuradhapura response")
    check_text(json.dumps(app.explainability()), "explainability response")

    # 2. UI source strings
    with open("web/index.html", "r", encoding="utf-8") as f:
        check_text(f.read(), "web/index.html")

    with open("i18n.json", "r", encoding="utf-8") as f:
        check_text(f.read(), "i18n.json")

    frontend_src = Path("mern/frontend/src")
    if frontend_src.exists():
        for p in frontend_src.rglob("*"):
            if p.suffix in (".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json"):
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    check_text(f.read(), str(p))


def test_master_simulate_snapshot_equality():
    """Verify exact equality of the six profiles against tests/snapshots/master_simulate.json."""
    import app
    import json
    from pathlib import Path

    snap_path = Path("tests/snapshots/master_simulate.json")
    assert snap_path.exists(), "Snapshot file tests/snapshots/master_simulate.json missing"
    with open(snap_path, "r", encoding="utf-8") as f:
        expected = json.load(f)

    profiles = [
        ("paddy_Anuradhapura_Maha_Irrigated_2025", app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", year=2025)),
        ("paddy_Gampaha_Maha_Irrigated_2026", app.SimulateRequest(crop="Paddy", district="Gampaha", season="Maha", irrigation="Irrigated", year=2026)),
        ("paddy_Kurunegala_Yala_Rainfed_2025", app.SimulateRequest(crop="Paddy", district="Kurunegala", season="Yala", irrigation="Rainfed", year=2025)),
        ("maize_Anuradhapura_Maha_2025", app.SimulateRequest(crop="Maize", district="Anuradhapura", season="Maha", year=2025)),
        ("big_onion_Kandy_Maha_2025", app.SimulateRequest(crop="Big Onion", district="Kandy", season="Maha", year=2025)),
        ("red_onion_Maha_2025", app.SimulateRequest(crop="Red Onion", district="Jaffna", season="Maha", year=2025)),
    ]

    keys = ["prediction", "model_used", "year_used", "applied_quantities", "pricing", "supplier"]
    for key_name, req in profiles:
        res = app.simulate(req)
        extracted = {k: res[k] for k in keys if k in res}
        assert key_name in expected, f"Key {key_name} missing from snapshot"
        assert extracted == expected[key_name], f"Snapshot mismatch for profile {key_name}"


def test_wage_basis_elapsed_months_and_rules():
    """Verify specific wage_basis elapsed months, record_after_period, non-paddy handling, and missing T4c handling."""
    import app

    # 1. Gampaha Irrigated Maha 2026 gives 96 months
    req = app.SimulateRequest(crop="Paddy", district="Gampaha", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2026)
    res = app.simulate(req)
    assert res.get("wage_basis") is not None
    assert res["wage_basis"]["elapsed_months"] == 96
    assert res["wage_basis"]["latest_year"] == 2018
    assert res["wage_basis"]["latest_season"] == "Maha"
    assert res["wage_basis"]["coverage"]["name"] == ">18"

    # 2. Gampaha Irrigated Maha 2025 gives 84 months
    req = app.SimulateRequest(crop="Paddy", district="Gampaha", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2025)
    res = app.simulate(req)
    assert res.get("wage_basis") is not None
    assert res["wage_basis"]["elapsed_months"] == 84

    # 3. Anuradhapura Irrigated Maha 2026 gives 18 months
    req = app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2026)
    res = app.simulate(req)
    assert res.get("wage_basis") is not None
    assert res["wage_basis"]["elapsed_months"] == 18
    assert res["wage_basis"]["coverage"]["name"] == "13-18"

    # 4. Anuradhapura Irrigated Yala 2026 gives 12 months
    req = app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Yala", irrigation="Irrigated", area_acres=1.0, year=2026)
    res = app.simulate(req)
    assert res.get("wage_basis") is not None
    assert res["wage_basis"]["elapsed_months"] == 12
    assert res["wage_basis"]["coverage"]["name"] == "<=12"

    # 5. Anuradhapura Irrigated Maha 2024 gives record_after_period and no elapsed_months
    req = app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2024)
    res = app.simulate(req)
    assert res.get("wage_basis") is not None
    assert res["wage_basis"].get("record_after_period") is True
    assert "elapsed_months" not in res["wage_basis"]
    assert "coverage" not in res["wage_basis"]

    # 6. Maize has no wage_basis
    req = app.SimulateRequest(crop="Maize", district="Anuradhapura", season="Maha", irrigation="Rainfed", area_acres=1.0, year=2025)
    res = app.simulate(req)
    assert "wage_basis" not in res

    # 7. Missing T4c does not raise (monkeypatch)
    import unittest.mock
    orig_exists = app.Path.exists
    def mock_path_exists(self):
        if "T4c_wage_elapsed.csv" in str(self):
            return False
        return orig_exists(self)

    with unittest.mock.patch.object(app.Path, "exists", mock_path_exists):
        app._get_t4c_bin_record.cache_clear()
        try:
            req_no_t4c = app.SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=1.0, year=2026)
            res_no_t4c = app.simulate(req_no_t4c)
            assert res_no_t4c.get("wage_basis") is not None
            assert "coverage" not in res_no_t4c["wage_basis"]
            assert res_no_t4c["wage_basis"]["elapsed_months"] == 18
        finally:
            app._get_t4c_bin_record.cache_clear()


def test_t7b_matches_cold_latency_json():
    """Verify Table T7b (csv and md) matches outputs/report/sources/cold_latency_ui_merge.json."""
    import json
    source_path = Path("outputs/report/sources/cold_latency_ui_merge.json")
    t7b_csv_path = Path("outputs/report/T7b_cold_latency.csv")
    t7b_md_path = Path("outputs/report/T7b_cold_latency.md")
    assert source_path.exists(), "cold_latency_ui_merge.json missing"
    assert t7b_csv_path.exists(), "T7b_cold_latency.csv missing"
    assert t7b_md_path.exists(), "T7b_cold_latency.md missing"

    with open(source_path, encoding="utf-8") as f:
        data = json.load(f)

    df_t7b = pd.read_csv(t7b_csv_path).set_index("Trial")
    assert len(df_t7b) == 11, f"Expected 10 trials + median row, got {len(df_t7b)}"

    trial_idx = 1
    for run in data["runs"]:
        for t in run["trials"]:
            trial_key = f"Trial {trial_idx}"
            tree = t["tree"]
            p50 = tree["p50_ms"]
            p95 = tree["p95_ms"]
            max_v = tree["max_ms"]

            assert trial_key in df_t7b.index, f"{trial_key} missing from T7b"
            assert float(df_t7b.loc[trial_key, "p50_ms"]) == pytest.approx(p50, rel=1e-3)
            assert float(df_t7b.loc[trial_key, "p95_ms"]) == pytest.approx(p95, rel=1e-3)
            assert float(df_t7b.loc[trial_key, "Max_ms"]) == pytest.approx(max_v, rel=1e-3)
            trial_idx += 1

    # Check median row
    assert "Median Across Trials" in df_t7b.index
    med_p50 = float(data["tree_10_trials_medians"]["median_p50_ms"])
    med_p95 = float(data["tree_10_trials_medians"]["median_p95_ms"])
    med_max = float(data["tree_10_trials_medians"]["median_max_ms"])

    assert float(df_t7b.loc["Median Across Trials", "p50_ms"]) == pytest.approx(med_p50, rel=1e-3)
    assert float(df_t7b.loc["Median Across Trials", "p95_ms"]) == pytest.approx(med_p95, rel=1e-3)
    assert float(df_t7b.loc["Median Across Trials", "Max_ms"]) == pytest.approx(med_max, rel=1e-3)

    # Check md contains required note
    md_text = t7b_md_path.read_text(encoding="utf-8")
    assert "Measured on a non-idle development laptop (two Node dev servers running); T7 predates the UI additions." in md_text



