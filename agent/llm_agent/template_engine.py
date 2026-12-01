"""
Deterministic Template Engine (agent/llm_agent/template_engine.py)
==================================================================
Renders verified factual responses directly from tool outputs using
templates.json when the LLM is bypassed, when number guard validation
fails twice, or during templates-only ablation experiments.
"""

from typing import Dict, Any, List, Optional, Union
import csv
import json
from pathlib import Path

from agent.llm_agent.config import TEMPLATES_PATH

_TEMPLATES: Optional[Dict[str, Any]] = None

def fmt_lkr(val: Any, default: str = "Unavailable") -> str:
    """Safely format numbers with comma grouping, handling None values without raising TypeError."""
    if val is None:
        return default
    try:
        return f"{float(val):,.2f}"
    except (ValueError, TypeError):
        return default


def get_templates() -> Dict[str, Any]:
    global _TEMPLATES
    if _TEMPLATES is None:
        if not TEMPLATES_PATH.exists():
            raise FileNotFoundError(f"Templates file not found at {TEMPLATES_PATH}")
        with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
            _TEMPLATES = json.load(f)
    return _TEMPLATES


def render_cost_estimate(data: Dict[str, Any], lang: str = "en") -> str:
    if data.get('engine') == 'cost_estimator':
        pred = data['predicted_cost']
        return (f"{data['crop']} in {data['district']}, {data['season']}, {data['irrigation_type']}, {data['area_acres']:g} acres:\n"
                f"Predicted full economic cost: Rs {fmt_lkr(pred['economic_cost_lkr'])}.\n"
                f"Estimated cash cost: Rs {fmt_lkr(pred['cash_cost_lkr'])}.\n"
                f"80% model range for this area/scenario: Rs {fmt_lkr(data['interval_low'])}–{fmt_lkr(data['interval_high'])}.\n"
                f"Source: Cost Estimator engine ({data['model_version']}). "
                f"Model inputs: year {data['engine_inputs']['year_start']}, USD/LKR {data['engine_inputs']['usd_lkr_rate']:g}.\n"
                + data['sensitivity_note'])
    """Renders cost estimate and break-even information directly from estimate_cost output."""
    templates = get_templates()
    template = templates.get("cost_estimate", {}).get(lang, templates["cost_estimate"]["en"])

    crop = data.get("crop", "Crop")
    district = data.get("district", "District")
    season = data.get("season", "Season")
    irrigation = data.get("irrigation_type", "Irrigated")
    area_acres = data.get("area_acres", 1.0)

    pred = data.get("predicted_cost", {})
    econ_total = pred.get("economic_cost_lkr")
    econ_per_ac = pred.get("economic_cost_per_acre_lkr")
    cash_total = pred.get("cash_cost_lkr")

    typ_cost = data.get("typical_cost_estimate_lkr")
    cost_note = data.get("cost_reading_note", "")
    lo = data.get("interval_low")
    hi = data.get("interval_high")

    # Compile flag warnings
    flags_list = []
    if data.get("low_evidence"):
        flags_list.append("Note: Evidence is limited for this crop; no recommendation is made.")
    if data.get("reference_margin_low_sample"):
        flags_list.append("Note: Reference survey sample size is small (< 3 records).")
    if data.get("latest_price_year_stale"):
        flags_list.append("Note: Latest observed survey price is older than 2023 and too old to compare.")
    flags_text = "\n".join(flags_list)

    cost_str = template.format(
        crop=crop,
        district=district,
        season=season,
        irrigation=irrigation,
        area_acres=f"{area_acres:.1f}" if area_acres != int(area_acres) else f"{int(area_acres)}",
        predicted_economic_cost_lkr=fmt_lkr(econ_total),
        predicted_cost_per_acre_lkr=fmt_lkr(econ_per_ac),
        typical_cost_estimate_lkr=fmt_lkr(typ_cost),
        cost_reading_note=cost_note,
        interval_low=fmt_lkr(lo),
        interval_high=fmt_lkr(hi),
        cash_cost_lkr=fmt_lkr(cash_total),
        flags_text=flags_text
    )

    # Attach break-even if available
    be_adj = data.get("break_even_price_adjusted_lkr_kg")
    p_obs = data.get("latest_observed_farm_gate_price")
    p_yr = data.get("latest_observed_price_year")
    if be_adj is not None and p_obs is not None and p_yr is not None:
        be_template = templates.get("break_even", {}).get(lang, templates["break_even"]["en"])
        be_unadj = data.get("break_even_price_lkr_kg", be_adj)
        gap_exp = data.get("break_even_gap_adjusted_explanation", "")
        stale_note = "Price comparison unavailable: survey price is too old." if data.get("latest_price_year_stale") else ""
        be_str = be_template.format(
            crop=crop,
            break_even_price_adjusted_lkr_kg=f"{be_adj:.2f}",
            latest_observed_farm_gate_price=f"{p_obs:.2f}",
            latest_observed_price_year=p_yr,
            break_even_gap_adjusted_explanation=gap_exp,
            break_even_price_lkr_kg=f"{be_unadj:.2f}" if be_unadj else f"{be_adj:.2f}",
            stale_note=stale_note
        )
        cost_str += "\n\n" + be_str

    # Attach reference margin if available (Tier A)
    ref_note = data.get("reference_margin_note")
    if ref_note and data.get("margin_status") == "reference_only":
        ref_template = templates.get("reference_margin", {}).get(lang, templates["reference_margin"]["en"])
        cost_str += "\n\n" + ref_template.format(
            crop=crop,
            district=district,
            season=season,
            irrigation=irrigation,
            reference_margin_note=ref_note,
            flags_text=""
        )

    return cost_str.strip()


def render_benchmark(data: Dict[str, Any], lang: str = "en") -> str:
    """Renders cost benchmark output directly from benchmark_cost output."""
    templates = get_templates()
    template = templates.get("benchmark_cost", {}).get(lang, templates["benchmark_cost"]["en"])

    cls_raw = data.get("classification", "inside")
    if cls_raw == "below":
        cls_text = "below the usual range for this crop" if lang == "en" else "සාමාන්‍ය පරාසයට වඩා අඩුය [NEEDS NATIVE REVIEW]"
    elif cls_raw == "above":
        cls_text = "above the usual range for this crop" if lang == "en" else "සාමාන්‍ය පරාසයට වඩා වැඩිය [NEEDS NATIVE REVIEW]"
    else:
        cls_text = "inside the usual range for this crop" if lang == "en" else "සාමාන්‍ය පරාසය තුළ පවතී [NEEDS NATIVE REVIEW]"

    rep = data.get("reported_cost_per_acre_lkr")
    pred = data.get("predicted_cost_per_acre_lkr")
    typ = data.get("typical_cost_per_acre_lkr", data.get("typical_cost_estimate_lkr"))
    cost_note = data.get("cost_reading_note", "")
    lo = data.get("interval_low")
    hi = data.get("interval_high")
    cov_note = data.get("interval_coverage_note", "")

    return template.format(
        crop=data.get("crop", "Crop"),
        district=data.get("district", "District"),
        season=data.get("season", "Season"),
        reported_cost_per_acre_lkr=fmt_lkr(rep),
        classification_text=cls_text,
        predicted_cost_per_acre_lkr=fmt_lkr(pred),
        typical_cost_estimate_lkr=fmt_lkr(typ),
        cost_reading_note=cost_note,
        interval_low=fmt_lkr(lo),
        interval_high=fmt_lkr(hi),
        interval_coverage_note=cov_note
    ).strip()


def render_compare_scenarios(data: Dict[str, Any], lang: str = "en") -> str:
    """Renders scenario ranking output directly from compare_scenarios output."""
    templates = get_templates()
    template = templates.get("compare_scenarios", {}).get(lang, templates["compare_scenarios"]["en"])

    district = data.get("district", "District")
    season = data.get("season")
    season_text = season if season else ("all seasons" if lang == "en" else "සියලු කන්න [NEEDS NATIVE REVIEW]")

    years = data.get("reference_years_used", [])
    years_text = ", ".join(str(y) for y in years) if years else ("recent years" if lang == "en" else "මෑත වසර [NEEDS NATIVE REVIEW]")
    reason = data.get("ranking_validated_reason", "Rankings are not validated over historical intuition.")

    ranked_items_list = []
    for r in data.get("ranked", []):
        crop = r.get("crop")
        seas = r.get("season")
        irr = r.get("irrigation_type")
        rnk = r.get("rank")
        margin = r.get("reference_margin_latest_lkr")
        yr = r.get("reference_margin_year") or "recent"
        n = r.get("reference_margin_n") or 0
        typ = r.get("typical_cost_estimate_lkr")
        if lang == "en":
            ranked_items_list.append(
                f"- Rank {rnk}: {crop} ({seas} {irr}): Reference margin Rs {fmt_lkr(margin)} in {yr} (N={n}). Typical cost: Rs {fmt_lkr(typ)}."
            )
        else:
            ranked_items_list.append(
                f"- ස්ථානය {rnk}: {crop} ({seas} {irr}): පසුගිය ආන්තිකය රු {fmt_lkr(margin)} ({yr}, N={n}). සාමාන්‍ය වියදම: රු {fmt_lkr(typ)}. [NEEDS NATIVE REVIEW]"
            )

    not_rank_items_list = []
    for nr in data.get("not_rankable", []):
        crop = nr.get("crop")
        seas = nr.get("season")
        irr = nr.get("irrigation_type")
        r_reason = nr.get("not_rankable_reason", "Not enough records")
        pred_c = nr.get("predicted_economic_cost_lkr")
        if lang == "en":
            not_rank_items_list.append(
                f"- {crop} ({seas} {irr}): Excluded because {r_reason}. Predicted cost: Rs {fmt_lkr(pred_c)}."
            )
        else:
            not_rank_items_list.append(
                f"- {crop} ({seas} {irr}): ඇතුළත් නොකළේ {r_reason} නිසාය. පුරෝකථිත වියදම: රු {fmt_lkr(pred_c)}. [NEEDS NATIVE REVIEW]"
            )

    ranked_items = "\n".join(ranked_items_list) if ranked_items_list else ("No scenarios qualified for ranking." if lang == "en" else "ශ්‍රේණිගත කිරීමට සුදුසු බෝග නොමැත. [NEEDS NATIVE REVIEW]")
    not_rank_items = "\n".join(not_rank_items_list) if not_rank_items_list else ("None" if lang == "en" else "නැත [NEEDS NATIVE REVIEW]")

    return template.format(
        district=district,
        season_text=season_text,
        ranking_validated_reason=reason,
        reference_years_text=years_text,
        ranked_items=ranked_items,
        not_rankable_items=not_rank_items
    ).strip()


def render_not_supported(lever_name: str, reason: str, lang: str = "en") -> str:
    """Renders unsupported management lever refusal message."""
    templates = get_templates()
    template = templates.get("not_supported_lever", {}).get(lang, templates["not_supported_lever"]["en"])
    return template.format(lever_name=lever_name, reason=reason).strip()


def render_not_enough_data(subject: str, lang: str = "en") -> str:
    """Renders not enough survey data notice."""
    templates = get_templates()
    template = templates.get("not_enough_data", {}).get(lang, templates["not_enough_data"]["en"])
    return template.format(query_subject=subject).strip()


def render_missing_parameter(params: str, lang: str = "en") -> str:
    """Renders clarifying question for missing required parameters."""
    templates = get_templates()
    template = templates.get("missing_parameter", {}).get(lang, templates["missing_parameter"]["en"])
    return template.format(missing_params=params).strip()


def render_general_refusal(lang: str = "en") -> str:
    """Renders general safety boundary refusal."""
    templates = get_templates()
    return templates.get("general_refusal", {}).get(lang, templates["general_refusal"]["en"]).strip()


def render_fallback_from_tool(
    *args,
    lang: str = "en",
    language: Optional[str] = None,
    **kwargs,
) -> str:
    """Dispatches the appropriate deterministic template based on tool name and result.
    
    Supports:
    - render_fallback_from_tool(tool_outputs_list, language="en")
    - render_fallback_from_tool(tool_dict, language="en")
    - render_fallback_from_tool(tool_name, tool_result, lang="en")
    """
    effective_lang = language or lang or "en"

    # Case 1: Two positional arguments (tool_name, tool_result)
    if len(args) == 2 and isinstance(args[0], str) and isinstance(args[1], dict):
        tool_name, tool_result = args[0], args[1]
    elif len(args) == 1:
        item = args[0]
        if isinstance(item, list) and len(item) > 0:
            tool_result = item[0]
        elif isinstance(item, dict):
            tool_result = item
        else:
            return render_general_refusal(effective_lang)

        # Infer tool name from result fields
        if "ranked" in tool_result or "not_rankable" in tool_result:
            tool_name = "compare_scenarios"
        elif "classification" in tool_result and "reported_cost" in str(tool_result):
            tool_name = "benchmark_cost"
        elif "not_supported_levers" in tool_result:
            tool_name = "explain_limits"
        elif "supported_crops" in tool_result or "candidate_crops" in tool_result:
            tool_name = "list_supported_options"
        elif "peak_months" in tool_result or "average_retail_price_lkr_kg" in tool_result:
            tool_name = "get_price_seasonality"
        elif "harvest_window" in tool_result or "start_month" in tool_result:
            tool_name = "get_planting_window"
        else:
            tool_name = "estimate_cost"
    else:
        return render_general_refusal(effective_lang)

    if tool_name == "estimate_cost":
        if tool_result.get('status') in {'not_supported', 'error'}:
            return tool_result.get('message') or tool_result.get('reason') or 'A cost prediction is unavailable for these inputs.'
        if tool_result.get("status") == "not_observed":
            if tool_result.get('supported_options'):
                local = [o for o in tool_result['supported_options'] if o['District'] == tool_result.get('district')]
                options = local or tool_result['supported_options']
                lines = [tool_result.get('reason') or 'This exact combination is not present in the cost survey.']
                lines.append('Available survey combinations include:')
                lines.extend(f"• {o['District']}, {o['Season']}, {o['Irrigation_Type']}" for o in options[:5])
                lines.append('Your location was not changed. Which recorded combination would you like to examine?')
                return '\n'.join(lines)
            subj = f"{tool_result.get('crop')} in {tool_result.get('district')}"
            return render_not_enough_data(subj, effective_lang)
        return render_cost_estimate(tool_result, effective_lang)
    elif tool_name == "benchmark_cost":
        return render_benchmark(tool_result, effective_lang)
    elif tool_name == "compare_scenarios":
        return render_compare_scenarios(tool_result, effective_lang)
    elif tool_name == "explain_limits":
        return render_not_supported(
            "the requested management adjustment",
            "This action is not supported by Department of Agriculture statistical cost models.",
            effective_lang,
        )
    elif tool_name == "list_supported_options":
        crops = tool_result.get("supported_crops") or tool_result.get("candidate_crops") or []
        dist = tool_result.get("district", "")
        crops_str = ", ".join(crops) if crops else "None"
        if effective_lang == "en":
            return f"Historically surveyed crops for {dist} in Department of Agriculture records: {crops_str}.\n{tool_result.get('suitability_disclaimer', '')}"
        else:
            return f"{dist} දිස්ත්‍රික්කය සඳහා කෘෂිකර්ම දෙපාර්තමේන්තුවේ වාර්තා වූ බෝග: {crops_str}. [NEEDS NATIVE REVIEW]\n{tool_result.get('suitability_disclaimer', '')}"
    elif tool_name == "get_planting_window":
        crop = tool_result.get("crop", "")
        if tool_result.get("status") == "calendar_supported":
            win = tool_result.get("harvest_window", "")
            return f"Department of Agriculture calendar window for {crop}: {win}."
        else:
            return f"Department of Agriculture planting timing is not modeled for {crop} (NO_CALENDAR: planting timing not supported)."
    elif tool_name == "get_price_seasonality":
        crop = tool_result.get("crop", "the crop")
        if tool_result.get("status") == "success":
            avg = tool_result.get("average_retail_price_lkr_kg")
            pk = tool_result.get("peak_retail_month") or tool_result.get("peak_month_name") or "peak season"
            tr = tool_result.get("lowest_retail_month") or tool_result.get("trough_month_name") or "lowest season"
            avg_str = f"Rs {fmt_lkr(avg)}/kg" if avg is not None else "seasonal average"
            if effective_lang == "en":
                return f"Historical seasonal retail price index for {crop}: 4-year average retail price is {avg_str}, with seasonal peak in {pk} and lowest prices in {tr}."
            else:
                return f"{crop} සඳහා ඓතිහාසික මිල දර්ශකය: සාමාන්‍ය සිල්ලර මිල {avg_str} වන අතර, උපරිම මිල {pk} සහ අවම මිල {tr} වේ. [NEEDS NATIVE REVIEW]"
        else:
            return tool_result.get("message", f"Price seasonality is not available for {crop}.")
    return render_general_refusal(effective_lang)


def render_not_understood(lang: str = "en") -> str:
    """Renders a polite fallback when the query intent or required slots cannot be extracted."""
    templates = get_templates()
    tmpl = templates.get("not_understood", {})
    return tmpl.get(lang, tmpl.get("en", "I could not understand your request. Please rephrase specifying crop, district, and season."))


def load_template_corrections(
    csv_path: Union[str, Path],
    templates_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Reads reviewed Sinhala corrections from template_strings_review_sheet.csv into templates.json."""
    csv_path = Path(csv_path)
    target_path = Path(templates_path) if templates_path else TEMPLATES_PATH

    if not csv_path.exists():
        raise FileNotFoundError(f"Review CSV not found: {csv_path}")
    if not target_path.exists():
        raise FileNotFoundError(f"Templates JSON not found: {target_path}")

    with open(target_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated_count = 0
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = row.get("string_key", "").strip()
            # Check both possible correction column names
            corr = (row.get("correction_column") or row.get("correction") or "").strip()
            if key and corr and key in data:
                if isinstance(data[key], dict):
                    data[key]["si"] = corr
                    updated_count += 1
                elif isinstance(data[key], str):
                    data[key] = corr
                    updated_count += 1

    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    global _TEMPLATES
    if target_path == TEMPLATES_PATH:
        _TEMPLATES = data
    else:
        _TEMPLATES = None
    return data


