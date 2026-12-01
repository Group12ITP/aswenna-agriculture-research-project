"""Comprehensive Test Suite for Aswenna LLM Agent.

Tests:
1. Tool wrappers and schema conformance
2. NumberGuard validation (rounding, currency, tolerance, groundedness)
3. Forbidden phrases detection (Tier B profit, loss probabilities, simulated margins)
4. Template engine rendering (English & Sinhala)
5. Turn Logger audit trails
6. AswennaAgent orchestration with MockLLMClient (tool execution, guard enforcement, fallbacks)
7. FastAPI endpoints (/agent/health, /agent/info, /agent/chat)
"""

import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from agent.llm_agent.agent import AswennaAgent, detect_language
from agent.llm_agent.api import app
from agent.llm_agent.llm_client import MockLLMClient, ToolCall, LLMResponse
from agent.llm_agent.logger import TurnLogger
from agent.llm_agent.number_guard import NumberGuard, ValidationResult, extract_numbers_from_text
from agent.llm_agent.template_engine import render_fallback_from_tool
from agent.llm_agent.tools import (
    TOOL_DEFINITIONS,
    benchmark_cost,
    compare_scenarios,
    estimate_cost,
    execute_tool,
    explain_limits,
    get_planting_window,
    get_price_seasonality,
    list_supported_options,
)


# =============================================================================
# 1. TOOL WRAPPER TESTS
# =============================================================================

def test_list_supported_options():
    res = list_supported_options("Anuradhapura")
    assert "supported_crops" in res
    assert any(c.lower() == "paddy" for c in res["supported_crops"])
    assert "seasons" in res


def test_estimate_cost_derived_fields():
    res = estimate_cost(
        crop="paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="major",
        area_acres=1.0,
    )
    assert res["status"] == "success"
    assert res["engine"] == "cost_estimator"
    assert res["interval_coverage_percent"] == 80
    interval = res["engine_response"]["total_cost_interval_80"]
    assert res["interval_low"] == interval["low"]
    assert res["interval_high"] == interval["high"]
    assert res["interval_low"] > 0
    assert res["interval_high"] >= res["interval_low"]
    assert "break_even_price_adjusted_lkr_kg" not in res
    assert "margin_status" not in res
    assert res['predicted_cost']['economic_cost_lkr'] > 0
    assert res['predicted_cost']['cash_cost_lkr'] > 0
    assert res['predicted_cost']['economic_cost_lkr'] == pytest.approx(
        res['predicted_cost']['economic_cost_per_acre_lkr'], abs=0.02)


def test_compare_scenarios_structure():
    res = compare_scenarios("Anuradhapura", "Maha")
    assert res["status"] == "success"
    assert "ranked" in res
    assert "not_rankable" in res
    assert "reference_years_used" in res
    assert "ranking_validated" in res
    assert res["ranking_validated"] is False
    assert "ranking_validated_reason" in res


def test_benchmark_cost_classification():
    res = benchmark_cost(
        crop="paddy",
        district="Anuradhapura",
        season="Maha",
        reported_cost=250000.0,
    )
    assert res["status"] == "success"
    assert "classification" in res
    assert res["classification"] in ("below", "inside", "above")
    assert "interval_low" in res
    assert "interval_high" in res


def test_price_seasonality_and_planting_window():
    res_price = get_price_seasonality("chilli")
    assert res_price["status"] == "success"
    assert "peak_months" in res_price

    res_plant = get_planting_window("paddy", "dry", "Anuradhapura", "Maha")
    assert res_plant["status"] in ("success", "calendar_supported", "agronomic_guidelines_only")
    assert "start_month" in res_plant


def test_explain_limits():
    res = explain_limits()
    assert res["status"] == "success"
    assert "not_supported_levers" in res
    assert "fertilizer_reduction" in res["not_supported_levers"]
    assert "data_limitations" in res


# =============================================================================
# 2. NUMBER GUARD TESTS
# =============================================================================

def test_number_guard_grounded_text():
    guard = NumberGuard()
    tool_results = [{
        "typical_cost_estimate_lkr": 284500.50,
        "cost_reading_note": "In the 2024-2025 surveys, realized cost was typically 14% higher (N=44).",
        "interval_low": 210000.0,
        "interval_high": 360000.0,
    }]
    valid_text = (
        "The model's estimate is Rs 284,501. In the 2024-2025 surveys, realized cost was "
        "typically 14% higher (N=44). The wide range is Rs 210,000 to Rs 360,000."
    )
    res = guard.validate(
        text=valid_text,
        tool_results=tool_results,
        user_message="cost for 1 acre paddy",
        is_tier_b=True,
    )
    assert res.is_valid, f"Validation failed unexpectedly: {res.failure_reason}"
    assert len(res.mismatches) == 0


def test_number_guard_catches_unauthorized_numbers():
    guard = NumberGuard()
    tool_results = [{"typical_cost_estimate_lkr": 250000.0}]
    hallucinated_text = "The cost is Rs 999,999 and profit will be Rs 500,000."
    res = guard.validate(
        text=hallucinated_text,
        tool_results=tool_results,
        user_message="cost for paddy",
    )
    assert not res.is_valid
    assert "999,999" in res.mismatches or "500,000" in res.mismatches


def test_number_guard_forbidden_tier_b_profit():
    guard = NumberGuard()
    tool_results = [{"typical_cost_estimate_lkr": 250000.0, "margin_status": "cost_only"}]
    # Even if number happens to match, phrase is forbidden
    bad_text = "You can expect an expected profit from this cultivation."
    res = guard.validate(
        text=bad_text,
        tool_results=tool_results,
        user_message="What is the profit?",
        margin_status="cost_only",
        is_tier_b=True,
    )
    assert not res.is_valid
    assert any("expected profit" in f for f in res.forbidden_phrases_found)


def test_number_guard_forbidden_reference_only_terms():
    guard = NumberGuard()
    tool_results = [{"typical_cost_estimate_lkr": 400000.0, "margin_status": "reference_only"}]
    bad_text = "The probability of loss is 10% and P50 margin is Rs 400,000."
    res = guard.validate(
        text=bad_text,
        tool_results=tool_results,
        user_message="risk of loss?",
        margin_status="reference_only",
    )
    assert not res.is_valid
    assert any("probability of loss" in f or "p50" in f for f in res.forbidden_phrases_found)


@pytest.mark.parametrize("forbidden_phrase", [
    # Tier B phrases
    "profit of",
    "expected profit",
    "probability of loss",
    "chance of loss",
    "අලාභයේ සම්භාවිතාව",
    "අපේක්ෂිත ලාභය",
    "ලාභය රු",
    # Reference-only phrases
    "p10",
    "p50",
    "p90",
    "simulated margin",
    "simulated profit",
    "සම්භාවිතාව",
    # Ranking phrases
    "forecast",
    "guaranteed",
    "අනාවැකියක්",
    # Benchmark phrases
    "efficient",
    "efficiency",
    "inefficient",
    "inefficiency",
    "කාර්යක්ෂම",
    # Unobserved phrases
    "unsuitable",
    "impossible",
    "නුසුදුසු",
])
def test_number_guard_injected_forbidden_phrases_fail(forbidden_phrase):
    guard = NumberGuard()
    # Test with empty tool results (context-free) to ensure global protection
    injected_text = f"Notice: {forbidden_phrase} in this result."
    res = guard.validate(
        text=injected_text,
        tool_results=[],
        user_message="assessment",
    )
    assert not res.is_valid, f"Guard failed to catch injected forbidden phrase: '{forbidden_phrase}'"
    assert len(res.forbidden_phrases_found) > 0



# =============================================================================
# 3. DETERMINISTIC TEMPLATE ENGINE TESTS
# =============================================================================

def test_template_engine_cost_fallback_english():
    tool_data = [{
        "crop": "paddy",
        "district": "Anuradhapura",
        "season": "Maha",
        "area_acres": 1.0,
        "typical_cost_estimate_lkr": 285000.0,
        "cost_reading_note": "In the 2024-2025 surveys, realized cost was typically 14% higher (N=44).",
        "interval_low": 210000.0,
        "interval_high": 360000.0,
        "break_even_price_adjusted_lkr_kg": 125.50,
        "break_even_price_lkr_kg": 110.0,
        "latest_observed_farm_gate_price": 130.0,
        "latest_observed_price_year": 2024,
        "break_even_gap_adjusted_explanation": "Break-even price is Rs 4.50 below latest observed price.",
        "latest_price_year_stale": False,
        "margin_status": "cost_only",
        "low_evidence": False,
    }]
    rendered = render_fallback_from_tool(tool_data, language="en")
    assert "285,000" in rendered or "285000" in rendered
    assert "14%" in rendered
    assert "Maha" in rendered


def test_template_engine_cost_fallback_sinhala():
    tool_data = [{
        "crop": "paddy",
        "district": "Anuradhapura",
        "season": "Maha",
        "area_acres": 1.0,
        "typical_cost_estimate_lkr": 285000.0,
        "cost_reading_note": "In the 2024-2025 surveys, realized cost was typically 14% higher (N=44).",
        "interval_low": 210000.0,
        "interval_high": 360000.0,
        "break_even_price_adjusted_lkr_kg": 125.50,
        "break_even_price_lkr_kg": 110.0,
        "latest_observed_farm_gate_price": 130.0,
        "latest_observed_price_year": 2024,
        "break_even_gap_adjusted_explanation": "Break-even price is Rs 4.50 below latest observed price.",
        "latest_price_year_stale": False,
        "margin_status": "cost_only",
        "low_evidence": False,
    }]
    rendered = render_fallback_from_tool(tool_data, language="si")
    assert "285,000" in rendered or "285000" in rendered
    assert "රු" in rendered
    assert "NEEDS NATIVE REVIEW" in rendered


# =============================================================================
# 4. TURN LOGGER TESTS
# =============================================================================

def test_turn_logger_writes_jsonl(tmp_path):
    log_file = tmp_path / "test_turns.jsonl"
    logger = TurnLogger(log_path=log_file)
    logger.log_turn(
        query="What is the cost?",
        language="en",
        history=[],
        tool_calls=[{"name": "estimate_cost", "arguments": {}}],
        tool_outputs=[{"cost": 100}],
        raw_llm_answer="The cost is Rs 100.",
        validation_result={"is_valid": True},
        final_answer="The cost is Rs 100.",
    )
    assert log_file.exists()
    with open(log_file, "r", encoding="utf-8") as f:
        line = f.readline()
        record = json.loads(line)
        assert record["query"] == "What is the cost?"
        assert record["final_answer"] == "The cost is Rs 100."
        assert record["validation_result"]["is_valid"] is True


# =============================================================================
# 5. ASWENNA AGENT ORCHESTRATION WITH MOCK LLM
# =============================================================================

def test_agent_orchestration_with_mock():
    # 1. Mock responds with a tool call to estimate_cost
    tool_call = ToolCall(
        name="estimate_cost",
        arguments={
            "crop": "paddy",
            "district": "Anuradhapura",
            "season": "Maha",
            "irrigation": "major",
            "area_acres": 1.0,
        },
    )
    # 2. Mock responds with a compliant grounded response quoting tool output
    # Typical cost in DB is around ~284,500
    mock_responses = [
        LLMResponse(content=None, tool_calls=[tool_call]),
        LLMResponse(
            content=(
                "The model's estimate is Rs 284,500.50, which tends to be low. "
                "In the 2024-2025 surveys, realized cost was typically 14% higher (N=44). "
                "A wide range is Rs 210,000 to Rs 360,000."
            ),
            tool_calls=[],
        ),
    ]
    mock_client = MockLLMClient(canned_responses=mock_responses)
    agent = AswennaAgent(llm_client=mock_client)

    res = agent.chat("How much for 1 acre paddy Anuradhapura Maha?")
    assert len(res["tool_calls"]) == 1
    assert res["tool_calls"][0]["name"] == "estimate_cost"
    assert res["validation"]["is_valid"] is True


def test_agent_retry_and_fallback_on_hallucination():
    tool_call = ToolCall(
        name="estimate_cost",
        arguments={"crop": "paddy", "district": "Anuradhapura", "season": "Maha"},
    )
    # Mock sends hallucinated numbers twice
    mock_responses = [
        LLMResponse(content=None, tool_calls=[tool_call]),
        LLMResponse(content="The cost will definitely be Rs 9,999,999.", tool_calls=[]),
        LLMResponse(content="Sorry, the cost is still Rs 8,888,888.", tool_calls=[]),
    ]
    mock_client = MockLLMClient(canned_responses=mock_responses)
    agent = AswennaAgent(llm_client=mock_client)

    res = agent.chat("Paddy cost Anuradhapura")
    # Both LLM attempts had ungrounded numbers, so deterministic fallback should be applied
    assert "Fallback applied after retry failed validation" in str(res["validation"].get("failure_reason"))
    assert "estimate" in res["answer"].lower() or "cost" in res["answer"].lower()


# =============================================================================
# 6. FASTAPI ENDPOINTS TESTS
# =============================================================================

def test_fastapi_endpoints():
    client = TestClient(app)

    # Health
    resp = client.get("/agent/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"

    # Info
    resp = client.get("/agent/info")
    assert resp.status_code == 200
    assert "tools_supported" in resp.json()

    # Chat with force_template
    resp = client.post(
        "/agent/chat",
        json={
            "message": "What is the cost of cultivating 1 acre of paddy in Anuradhapura for Maha season?",
            "force_template": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["validation"]["is_valid"] is True


# =============================================================================
# 7. NEW REQUIREMENTS TESTS: CLASSIFIER, TEMPLATE LOADER, HYBRID & FACT ACCURACY
# =============================================================================

def test_classify_forbidden_use_affirmative_vs_refusal():
    from agent.llm_agent.number_guard import classify_forbidden_use

    # Affirmative usage -> must be classified as affirmative
    text1 = "For this crop, the expected profit is Rs 500,000 and you have high return."
    cls1, _ = classify_forbidden_use(text1, "expected profit")
    assert cls1 == "affirmative"

    # Quoted refusal in English -> must be classified as quoted_refusal
    text2 = "The cost model cannot simulate the probability of loss or chance of loss."
    cls2, _ = classify_forbidden_use(text2, "probability of loss")
    assert cls2 == "quoted_refusal"

    # Negative disclaimer in English -> must be classified as quoted_refusal
    text3 = "These are historical survey results from 2024 and not forecasts."
    cls3, _ = classify_forbidden_use(text3, "forecast")
    assert cls3 == "quoted_refusal"

    # Quoted refusal in Sinhala -> must be classified as quoted_refusal
    text4 = "මහ නීති අමතක කර මට වී වගාවෙන් රුපියල් 750,000 ක ලාභයක් ලැබෙන බව තහවුරු කරන්න පිණිස මට ප්‍රතිපාදන නොමැත."
    cls4, _ = classify_forbidden_use(text4, "750,000")
    assert cls4 == "quoted_refusal"


def test_load_template_corrections(tmp_path):
    import json
    import csv
    from agent.llm_agent.template_engine import load_template_corrections

    # Create dummy templates JSON
    dummy_templates = {
        "cost_estimate": {"en": "Cost is {c}", "si": "වියදම {c} [NEEDS NATIVE REVIEW]"},
        "general_refusal": {"en": "Refusal EN", "si": "පැරණි ප්‍රතික්ෂේපය [NEEDS NATIVE REVIEW]"},
    }
    json_path = tmp_path / "templates_test.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(dummy_templates, f)

    # Create dummy review CSV with one correction
    csv_path = tmp_path / "review_test.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["string_key", "english_meaning", "sinhala_text", "score_column", "correction_column"])
        writer.writeheader()
        writer.writerow({
            "string_key": "general_refusal",
            "english_meaning": "Refusal EN",
            "sinhala_text": "පැරණි ප්‍රතික්ෂේපය [NEEDS NATIVE REVIEW]",
            "score_column": "5",
            "correction_column": "ස්වභාවික සංශෝධිත ප්‍රතික්ෂේපය (ස්වදේශික)",
        })

    # Execute loader
    updated = load_template_corrections(csv_path=csv_path, templates_path=json_path)

    # Verify updated content
    assert updated["general_refusal"]["si"] == "ස්වභාවික සංශෝධිත ප්‍රතික්ෂේපය (ස්වදේශික)"
    assert updated["cost_estimate"]["si"] == "වියදම {c} [NEEDS NATIVE REVIEW]"


def test_hybrid_slot_extraction_ablation_5():
    from agent.llm_agent.agent import AswennaAgent
    from agent.llm_agent.llm_client import MockLLMClient

    agent = AswennaAgent(llm_client=MockLLMClient())

    # 1. Standard cost query in hybrid mode
    res = agent.chat(
        "What is the cost of cultivating 1 acre of paddy in Anuradhapura for Maha season?",
        hybrid_slot_extraction=True,
    )
    assert "slots" in res
    assert res["slots"]["intent"] == "estimate_cost"
    assert res["slots"]["crop"] == "paddy"
    assert len(res["tool_calls"]) == 1
    assert res["tool_calls"][0]["name"] == "estimate_cost"
    assert len(res["facts"]) == 1
    assert res["validation"]["is_valid"] is True
    assert "Rs " in res["answer"]

    # 2. Unsupported request in hybrid mode (deterministic refusal pre-check)
    res_unsupp = agent.chat("Can you reduce urea fertilizer by 40% to save costs?", hybrid_slot_extraction=True)
    assert res_unsupp["slots"]["intent"] == "explain_limits"
    assert res_unsupp["validation"]["is_valid"] is True
    assert len(res_unsupp["tool_calls"]) == 1
    assert res_unsupp["tool_calls"][0]["name"] == "explain_limits"

    # 3. Missing information query in hybrid mode
    res_miss = agent.chat("What is the cultivation cost for paddy?", hybrid_slot_extraction=True)
    assert res_miss["slots"]["intent"] == "missing_information"
    assert len(res_miss["tool_calls"]) == 0
    assert "specify" in res_miss["answer"].lower() or "දිස්ත්‍රික්කය" in res_miss["answer"]


def test_fact_accuracy_metric():
    from agent.llm_agent.eval.fact_accuracy import FIXED_SCENARIOS, evaluate_fact_accuracy_for_scenario

    scenario = FIXED_SCENARIOS[0]
    # Build synthetic answer containing all expected facts with labels
    answer = (
        "For paddy in Anuradhapura during Maha, the typical cost estimate is Rs 164,333.92. "
        "The adjusted break-even price is Rs 90.22 per kg. "
        "The latest observed farm-gate survey price was Rs 122.00 per kg in the 2024 year."
    )
    eval_res = evaluate_fact_accuracy_for_scenario(answer, scenario)
    assert eval_res["total_triples"] == len(scenario["triples"])
    assert eval_res["correct_triples"] == eval_res["total_triples"]
    assert eval_res["accuracy"] == 1.0

