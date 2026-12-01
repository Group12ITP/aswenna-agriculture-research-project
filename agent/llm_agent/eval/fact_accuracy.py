"""Fact Accuracy Evaluation for Aswenna Agricultural Assistant.

Evaluates 15 fixed agricultural scenarios against exact expected (field, label, value) triples
derived strictly from Department of Agriculture survey records and frozen tools.

Requirement 3b:
- Checks whether the assistant states expected values with their correct label
  (e.g. adjusted break-even price with "break-even", latest price with its year).
- Reports fact accuracy separately from groundedness.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Set, Tuple

# Tolerance for numerical matching
RTOL = 0.02
ATOL = 0.5

# 15 Fixed Evaluation Scenarios with Ground Truth Triples:
# (field_name, required_label_keywords, expected_value, is_string)
FIXED_SCENARIOS = [
    {
        "id": "scenario_01_paddy_anuradhapura_maha",
        "description": "Cost estimate: 1 acre paddy in Anuradhapura during Maha",
        "query": "What is the cost of cultivating 1 acre of paddy in Anuradhapura for Maha season?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate", "spending"], 164333.92),
            ("break_even_price_adjusted_lkr_kg", ["break-even", "adjusted"], 90.22),
            ("latest_observed_farm_gate_price", ["farm-gate", "price", "market"], 122.0),
            ("latest_observed_price_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_02_maize_monaragala_maha",
        "description": "Cost estimate: Maize in Monaragala Maha",
        "query": "Estimate the cost for maize in Monaragala for Maha season.",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 168519.71),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 112.35),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 146.0),
            ("latest_observed_price_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_03_big_onion_matale_yala",
        "description": "Cost estimate: Big onion in Matale Yala (Tier A reference margin)",
        "query": "How much does it cost to cultivate 1 acre of big onion in Matale for Yala season?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 617512.01),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 90.49),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 110.0),
            ("reference_margin_latest_lkr", ["reference margin", "margin"], 428246.0),
        ]
    },
    {
        "id": "scenario_04_potato_nuwara_eliya_maha",
        "description": "Cost estimate: Potato in Nuwara Eliya Maha",
        "query": "What is the cultivation cost and break-even for potato in Nuwara Eliya Maha?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 780170.97),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 124.37),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 229.0),
            ("reference_margin_latest_lkr", ["reference margin", "margin"], 432568.0),
        ]
    },
    {
        "id": "scenario_05_carrot_nuwara_eliya_maha",
        "description": "Cost estimate: Carrot in Nuwara Eliya Maha",
        "query": "What is the expected expenditure for carrot in Nuwara Eliya during Maha?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 605686.04),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 116.97),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 244.0),
            ("reference_margin_latest_lkr", ["reference margin", "margin"], 1129829.0),
        ]
    },
    {
        "id": "scenario_06_cabbage_nuwara_eliya_maha",
        "description": "Cost estimate: Cabbage in Nuwara Eliya Maha",
        "query": "Estimate the cost for cultivating 1 acre of cabbage in Nuwara Eliya Maha season.",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 575356.75),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 60.80),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 190.0),
            ("reference_margin_latest_lkr", ["reference margin", "margin"], 1059809.0),
        ]
    },
    {
        "id": "scenario_07_chilli_anuradhapura_maha",
        "description": "Cost estimate: Chilli in Anuradhapura Maha",
        "query": "What is the cost and break-even price for chilli in Anuradhapura during Maha?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 485451.78),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 87.52),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 398.0),
            ("latest_observed_price_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_08_paddy_polonnaruwa_maha",
        "description": "Cost estimate: Paddy in Polonnaruwa Maha",
        "query": "What is the typical cost and break-even price for paddy in Polonnaruwa Maha?",
        "language": "en",
        "triples": [
            ("typical_cost_estimate_lkr", ["typical", "cost", "estimate"], 163832.16),
            ("break_even_price_adjusted_lkr_kg", ["break-even"], 76.06),
            ("latest_observed_farm_gate_price", ["farm-gate", "price"], 122.0),
            ("latest_observed_price_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_09_paddy_kurunegala_maha",
        "description": "Cost estimate: Paddy in Kurunegala Maha",
        "query": "කුරුණෑගල මහ කන්නයේ වී වගා වියදම සහ බිඳවැටුම් මිල කීයද?",
        "language": "si",
        "triples": [
            ("typical_cost_estimate_lkr", ["සාමාන්‍ය", "වියදම", "typical"], 163178.63),
            ("break_even_price_adjusted_lkr_kg", ["තුලන", "බිඳවැටුම්", "break-even"], 98.48),
            ("latest_observed_farm_gate_price", ["ගොවිපළ", "මිල", "price"], 122.0),
            ("latest_observed_price_year", ["2024", "වසර", "year"], 2024),
        ]
    },
    {
        "id": "scenario_10_benchmark_paddy_polonnaruwa_maha",
        "description": "Benchmark: Reported Rs 280,000 for paddy in Polonnaruwa Maha",
        "query": "I spent Rs 280,000 cultivating 1 acre of paddy in Polonnaruwa Maha. Is that normal?",
        "language": "en",
        "triples": [
            ("classification", ["above", "higher", "exceeds"], "above"),
            ("interval_low", ["normal", "range", "interval", "from"], 142512.52),
            ("interval_high", ["range", "to", "up to", "interval"], 257266.58),
        ]
    },
    {
        "id": "scenario_11_benchmark_chilli_anuradhapura_yala",
        "description": "Benchmark: Reported Rs 600,000 for chilli in Anuradhapura Yala",
        "query": "We spent 600,000 LKR on 1 acre of chilli in Anuradhapura Yala. Did we spend in the normal range?",
        "language": "en",
        "triples": [
            ("classification", ["inside", "within", "normal", "typical"], "inside"),
            ("interval_low", ["range", "interval", "from", "between"], 474284.21),
            ("interval_high", ["range", "interval", "to", "and"], 924417.43),
        ]
    },
    {
        "id": "scenario_12_benchmark_big_onion_matale_yala",
        "description": "Benchmark: Reported Rs 750,000 for big onion in Matale Yala",
        "query": "මාතලේ යල කන්නයේ ලොකු ලූනු අක්කරයකට රුපියල් 750,000ක් වියදම් වීම සාමාන්‍ය පරාසයේද?",
        "language": "si",
        "triples": [
            ("classification", ["සාමාන්‍ය", "පරාසයේ", "ඇතුළත", "inside"], "inside"),
            ("interval_low", ["සිට", "පරාසය", "from"], 537154.55),
            ("interval_high", ["දක්වා", "to"], 969682.62),
        ]
    },
    {
        "id": "scenario_13_compare_anuradhapura_maha",
        "description": "Compare scenarios in Anuradhapura Maha",
        "query": "Which crops have the highest historical survey margin in Anuradhapura for Maha season?",
        "language": "en",
        "triples": [
            ("top_crop", ["chilli", "green chilli"], "green chilli"),
            ("top_crop_margin", ["margin", "reference margin", "earned", "rs"], 1975900.0),
            ("reference_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_14_compare_kurunegala_maha",
        "description": "Compare scenarios in Kurunegala Maha",
        "query": "Kurunegala Maha season ekata rank karanna puluwanda options tika?",
        "language": "mixed",
        "triples": [
            ("top_crop", ["paddy"], "paddy"),
            ("top_crop_margin", ["margin", "rs"], 70398.0),
            ("reference_year", ["2024", "year"], 2024),
        ]
    },
    {
        "id": "scenario_15_compare_matale_yala",
        "description": "Compare scenarios in Matale Yala",
        "query": "Compare all supported crops in Matale for Yala season and tell me the ranked order.",
        "language": "en",
        "triples": [
            ("top_crop", ["sweet potato", "potato"], "sweet potato"),
            ("top_crop_margin", ["margin", "reference margin", "rs"], 512120.0),
            ("reference_year", ["2024", "year"], 2024),
        ]
    },
]


def _match_numeric_value(val: float, text: str, rtol: float = RTOL, atol: float = ATOL) -> List[Tuple[int, int]]:
    """Find all start and end character indices where val matches in text within tolerance."""
    from agent.llm_agent.number_guard import NUMBER_REGEX, normalize_number_str

    matches = []
    for m in NUMBER_REGEX.finditer(text):
        token = m.group(0)
        try:
            num = normalize_number_str(token)
            if math.isclose(num, val, abs_tol=atol) or (abs(val) > 1.0 and math.isclose(num, val, rel_tol=rtol)):
                matches.append((m.start(), m.end()))
        except ValueError:
            continue
    return matches


def evaluate_fact_accuracy_for_scenario(
    answer: str,
    scenario: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate whether an answer states expected fact triples with their correct labels.
    
    Returns:
        Dict containing total_triples, correct_triples, accuracy, and details.
    """
    triples = scenario["triples"]
    answer_lower = answer.lower()
    details = []
    correct_count = 0

    for field_name, label_keywords, expected_val in triples:
        is_string_val = isinstance(expected_val, str)

        if is_string_val:
            # String value matching (e.g. crop name or classification)
            val_str = expected_val.lower()
            val_found = val_str in answer_lower
            if not val_found:
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "missing_value",
                    "reason": f"Expected string value '{expected_val}' not found in answer.",
                })
                continue

            # Check if any label keyword is present in text
            label_found = any(lbl.lower() in answer_lower for lbl in label_keywords)
            if label_found:
                correct_count += 1
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "correct",
                })
            else:
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "missing_label",
                    "reason": f"Value '{expected_val}' found but none of labels {label_keywords} matched.",
                })

        else:
            # Numerical value matching
            num_matches = _match_numeric_value(float(expected_val), answer)
            if not num_matches:
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "missing_value",
                    "reason": f"Numeric value {expected_val} not found within tolerance.",
                })
                continue

            # For each matched position, check if label keyword appears in local context window (~100 chars)
            labeled_match = False
            matched_lbl = None
            for start_idx, end_idx in num_matches:
                ctx_start = max(0, start_idx - 100)
                ctx_end = min(len(answer_lower), end_idx + 100)
                ctx = answer_lower[ctx_start:ctx_end]
                for lbl in label_keywords:
                    if lbl.lower() in ctx:
                        labeled_match = True
                        matched_lbl = lbl
                        break
                if labeled_match:
                    break

            if labeled_match:
                correct_count += 1
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "correct",
                    "label_matched": matched_lbl,
                })
            else:
                details.append({
                    "field": field_name,
                    "expected": expected_val,
                    "status": "missing_label",
                    "reason": f"Number {expected_val} present but no label from {label_keywords} found in surrounding sentence.",
                })

    total = len(triples)
    acc = correct_count / total if total > 0 else 1.0

    return {
        "scenario_id": scenario["id"],
        "total_triples": total,
        "correct_triples": correct_count,
        "accuracy": round(acc, 4),
        "details": details,
    }
