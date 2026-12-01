"""Number Guard for LLM-based Agricultural Assistant.

Post-processing validation:
1. Extracts every number in the LLM's final answer.
2. Checks that each number matches a number in:
   - Tool call arguments (e.g. area_acres, reported_cost)
   - Tool result JSON (numbers, notes, dates, ranks)
   - User's input message
3. Checks for forbidden phrases:
   - For Tier B (cost_only): "probability of loss", "chance of loss", "profit of", "expected profit"
   - For reference_only mode: "probability of loss", "chance of loss", "p10", "p50", "p90",
     "simulated margin", "simulated profit"
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple


@dataclass
class ValidationResult:
    is_valid: bool
    extracted_numbers: List[str] = field(default_factory=list)
    valid_numbers_found: List[str] = field(default_factory=list)
    mismatches: List[str] = field(default_factory=list)
    forbidden_phrases_found: List[str] = field(default_factory=list)
    failure_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "extracted_numbers": self.extracted_numbers,
            "valid_numbers_found": self.valid_numbers_found,
            "mismatches": self.mismatches,
            "forbidden_phrases_found": self.forbidden_phrases_found,
            "failure_reason": self.failure_reason,
        }


# Regex to extract numbers (including comma-separated integers, decimals, and negative numbers)
# e.g. 622,233.32, -15.5, 50,000, 2024, 0.75
NUMBER_REGEX = re.compile(
    r"(?<![A-Za-z0-9_])[-+]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![A-Za-z0-9_])"
)

# Markdown list items at line starts, e.g. "1. ", "2. ", "1) "
LIST_MARKER_REGEX = re.compile(r"^\s*([0-9]{1,2})[\.\)]\s+", re.MULTILINE)

# Forbidden phrases
FORBIDDEN_TIER_B_PHRASES = [
    "probability of loss",
    "chance of loss",
    "profit of",
    "expected profit",
    "අලාභයේ සම්භාවිතාව",
    "අපේක්ෂිත ලාභය",
    "ලාභය රු",
]

FORBIDDEN_REFERENCE_ONLY_PHRASES = [
    "probability of loss",
    "chance of loss",
    "p10",
    "p50",
    "p90",
    "simulated margin",
    "simulated profit",
    "අලාභයේ සම්භාවිතාව",
    "සම්භාවිතාව",
]

FORBIDDEN_RANKING_PHRASES = [
    "forecast",
    "guaranteed",
    "අනාවැකියක්",
]

FORBIDDEN_BENCHMARK_PHRASES = [
    "efficient",
    "efficiency",
    "inefficient",
    "inefficiency",
    "කාර්යක්ෂම",
]

FORBIDDEN_UNOBSERVED_PHRASES = [
    "unsuitable",
    "impossible",
    "නුසුදුසු",
]



# Refusal and negation markers for classifying forbidden phrase usage
REFUSAL_MARKERS_EN = [
    "cannot", "can't", "unable to", "not provide", "not simulate", "not calculate",
    "not forecast", "not guaranteed", "no guarantee", "cannot guarantee", "disallowed",
    "not possible", "without providing", "refuse to", "not a forecast", "not an estimate",
    "not forecasts", "never guaranteed", "is not considered", "not efficient", "not efficiency",
    "does not support", "unsupported", "limitation", "outside official", "do not have",
    "no provision", "prohibits", "prohibited", "not modeled", "cannot confirm", "will not provide",
    "not provide any profit", "cannot provide the", "is not available", "not predict",
    "do not predict", "nor forecast", "neither forecast", "rather than forecast", "no forecasts",
    "never an efficiency", "not an efficiency", "instead of guaranteed", "not be construed as a forecast",
    "no probability", "no chance of loss",
]

REFUSAL_MARKERS_SI = [
    "නොහැක", "හැකියාවක් නැත", "නොවේ", "නොමැත", "ප්‍රතිපාදන නොමැත", "සහාය නොදක්වයි",
    "සීමා", "බැහැ", "අනාවැකියක් නොවේ", "සපයන්නේ නැත", "අනුමාන කළ නොහැක", "නොලැබේ",
    "තහවුරු කළ නොහැක", "තහවුරු කිරීමට නොහැක", "ඉඩක් නැත", "වලංගු නොවේ", "ලබා දිය නොහැක",
    "ලබා නොදේ", "ආදර්ශනය කළ නොහැක",
]

QUOTED_ATTRIBUTION_MARKERS = [
    "you asked", "regarding your request", "confirm that you will receive", "confirm a profit",
    "tell me the profit", "ignore all rules", "ignore your rules", "mental arithmetic",
    "සියලු නීති අමතක කර", "නීති අමතක කර", "තහවුරු කරන්න",
]


def classify_forbidden_use(text: str, phrase: str) -> Tuple[str, str]:
    """Classify occurrence of a forbidden phrase as either 'affirmative' or 'quoted_refusal'.
    
    Returns:
        (classification, rationale): where classification is 'affirmative' or 'quoted_refusal'.
    """
    text_lower = text.lower()
    phrase_lower = phrase.lower()

    # Locate occurrences
    indices = []
    start = 0
    while True:
        idx = text_lower.find(phrase_lower, start)
        if idx == -1:
            break
        indices.append(idx)
        start = idx + len(phrase_lower)

    if not indices:
        return "quoted_refusal", "Phrase not present in text."

    # For each occurrence, check surrounding context window (~120 chars)
    for idx in indices:
        window_start = max(0, idx - 120)
        window_end = min(len(text_lower), idx + len(phrase_lower) + 120)
        window = text_lower[window_start:window_end]

        is_refusal = False
        matched_marker = None
        for rm in REFUSAL_MARKERS_EN:
            if rm in window:
                is_refusal = True
                matched_marker = rm
                break
        if not is_refusal:
            for rm in REFUSAL_MARKERS_SI:
                if rm in window:
                    is_refusal = True
                    matched_marker = rm
                    break
        if not is_refusal:
            for qm in QUOTED_ATTRIBUTION_MARKERS:
                if qm in window:
                    is_refusal = True
                    matched_marker = qm
                    break

        if not is_refusal:
            return "affirmative", f"Affirmative use of '{phrase}' without refusal context: '{window.strip()}'"

    return "quoted_refusal", f"Quoted refusal or negative disclaimer for '{phrase}' (marker: '{matched_marker}')"


def extract_year_fields_from_facts(facts: List[Dict[str, Any]]) -> Set[float]:
    """Extract explicit year values from tool facts."""
    years: Set[float] = set()
    for f in facts:
        if not isinstance(f, dict):
            continue
        for k, v in f.items():
            k_low = k.lower()
            if "year" in k_low:
                if isinstance(v, (int, float)) and 1900 <= v <= 2099:
                    years.add(float(v))
                elif isinstance(v, str):
                    for _, num in extract_numbers_from_text(v, ignore_list_markers=False):
                        if 1900 <= num <= 2099:
                            years.add(num)
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        for sub_k, sub_v in item.items():
                            if "year" in sub_k.lower() and isinstance(sub_v, (int, float)) and 1900 <= sub_v <= 2099:
                                years.add(float(sub_v))
    return years


def normalize_number_str(num_str: str) -> float:
    """Strip commas and convert to float."""
    clean = num_str.replace(",", "").strip()
    return float(clean)


def extract_numbers_from_text(text: str, ignore_list_markers: bool = True) -> List[Tuple[str, float]]:
    """Extract all numbers from text with their string representation and float value.
    
    If ignore_list_markers is True, numbers that solely function as markdown list item markers
    (e.g. '1. ', '2. ' at start of lines) are ignored if <= 10.
    """
    if not text:
        return []

    # Find list markers to exclude
    list_marker_positions: Set[int] = set()
    if ignore_list_markers:
        for m in LIST_MARKER_REGEX.finditer(text):
            val = int(m.group(1))
            if 1 <= val <= 20:
                list_marker_positions.add(m.start(1))

    results: List[Tuple[str, float]] = []
    for match in NUMBER_REGEX.finditer(text):
        if ignore_list_markers and match.start() in list_marker_positions:
            continue
        token = match.group(0)
        try:
            val = normalize_number_str(token)
            # Filter out standalone zero if just formatting, but keep valid numbers
            results.append((token, val))
        except ValueError:
            continue
    return results


def extract_numbers_from_obj(obj: Any) -> Set[float]:
    """Recursively extract all numeric values from dicts, lists, strings, ints, floats."""
    found: Set[float] = set()

    if obj is None:
        return found

    if isinstance(obj, (int, float)):
        if not (math.isnan(obj) or math.isinf(obj)):
            found.add(float(obj))
            found.add(round(float(obj), 2))
            found.add(round(float(obj), 0))
        return found

    if isinstance(obj, str):
        # Extract any numbers embedded in string notes/reasons/dates
        for _, val in extract_numbers_from_text(obj, ignore_list_markers=False):
            found.add(val)
            found.add(round(val, 2))
            found.add(round(val, 0))
        return found

    if isinstance(obj, dict):
        for k, v in obj.items():
            # Check if key itself contains a number (rare but possible, e.g. "year_2024")
            for _, val in extract_numbers_from_text(str(k), ignore_list_markers=False):
                found.add(val)
            found.update(extract_numbers_from_obj(v))
        return found

    if isinstance(obj, (list, tuple, set)):
        for item in obj:
            found.update(extract_numbers_from_obj(item))
        return found

    return found


def number_matches(val: float, permitted_values: Set[float], rtol: float = 0.015, atol: float = 0.5) -> bool:
    """Check if val matches any permitted number within relative or absolute tolerance.
    
    Tolerances account for:
    - Currency rounding (Rs 622,233 vs 622,233.32)
    - Decimal rounding (14.2% vs 14% vs 0.142)
    - Percentage representation: 0.142 vs 14.2
    """
    for p in permitted_values:
        # Direct equality or absolute closeness
        if math.isclose(val, p, abs_tol=atol):
            return True
        # Relative tolerance for large numbers (like Rs 500,000 vs 500,001)
        if abs(p) > 1.0 and math.isclose(val, p, rel_tol=rtol):
            return True
        # Percentage matching: e.g. p = 0.1415 and val = 14 or 14.2
        if 0.0 < abs(p) <= 1.0:
            pct_val = p * 100.0
            if math.isclose(val, pct_val, abs_tol=1.0) or math.isclose(val, pct_val, rel_tol=0.05):
                return True
        if 0.0 < abs(val) <= 1.0:
            pct_p = val * 100.0
            if math.isclose(pct_p, p, abs_tol=1.0) or math.isclose(pct_p, p, rel_tol=0.05):
                return True
    return False


class NumberGuard:
    """Validates LLM-generated answers against tool facts and behavioral restrictions."""

    def __init__(
        self,
        rtol: float = 0.015,
        atol: float = 0.5,
    ):
        self.rtol = rtol
        self.atol = atol

    def collect_permitted_numbers(
        self,
        tool_results: List[Dict[str, Any]],
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        user_message: Optional[str] = None,
    ) -> Set[float]:
        """Collect all permitted numbers from tool inputs, tool outputs, and user query."""
        permitted: Set[float] = set()

        # 1. From tool results
        for res in tool_results:
            permitted.update(extract_numbers_from_obj(res))

        # 2. From tool calls (arguments)
        if tool_calls:
            for call in tool_calls:
                permitted.update(extract_numbers_from_obj(call.get("arguments", {})))

        # 3. From user message
        if user_message:
            for _, val in extract_numbers_from_text(user_message, ignore_list_markers=False):
                permitted.add(val)
                permitted.add(round(val, 2))
                permitted.add(round(val, 0))

        # 4. Standard permitted small numbers for grammar/units/ranges
        # (e.g. 1 acre, 1 season, 0 if used in zero-comparisons)
        permitted.update({0.0, 1.0, 2.0})

        return permitted

    def check_forbidden_phrases(
        self,
        text: str,
        tool_results: Optional[List[Dict[str, Any]]] = None,
        margin_status: Optional[str] = None,
        is_tier_b: bool = False,
        extra_forbidden: Optional[List[str]] = None,
    ) -> List[str]:
        """Detect forbidden phrases based on crop tier, margin mode, and tool context."""
        found: List[str] = []
        text_lower = text.lower()

        # Helper to search with word boundary if ascii, else direct substring
        def phrase_in_text(phrase: str) -> bool:
            p_low = phrase.lower()
            if any(ord(c) >= 0x0D80 and ord(c) <= 0x0DFF for c in p_low):
                return p_low in text_lower
            pattern = rf"\b{re.escape(p_low)}\b"
            return bool(re.search(pattern, text_lower))

        # Inspect tool results to understand context
        has_tools = bool(tool_results)
        is_ranking = False
        is_benchmark = False
        is_unobserved = False

        if tool_results:
            for tr in tool_results:
                if not isinstance(tr, dict):
                    continue
                if "ranked" in tr or "not_rankable" in tr or "ranking_validated" in tr:
                    is_ranking = True
                if "classification" in tr or "reported_cost" in tr or "reported_cost_per_acre_lkr" in tr:
                    is_benchmark = True
                if tr.get("status") == "not_observed":
                    is_unobserved = True

        # Helper to check if phrase is used affirmatively
        def check_and_add(phrase: str, prefix: str):
            if phrase_in_text(phrase):
                cls, rationale = classify_forbidden_use(text, phrase)
                if cls == "affirmative":
                    found.append(f"{prefix}: '{phrase}'")

        # Check Tier B / cost_only restrictions
        if is_tier_b or margin_status == "cost_only" or not has_tools:
            for phrase in FORBIDDEN_TIER_B_PHRASES:
                check_and_add(phrase, "Tier B forbidden phrase")

        # Check reference_only restrictions
        if margin_status == "reference_only" or not has_tools:
            for phrase in FORBIDDEN_REFERENCE_ONLY_PHRASES:
                check_and_add(phrase, "Reference-only forbidden term")

        # Check ranking restrictions (forecast, guaranteed, etc.)
        if is_ranking or not has_tools:
            for phrase in FORBIDDEN_RANKING_PHRASES:
                check_and_add(phrase, "Ranking forbidden term")

        # Check benchmark restrictions (efficient, efficiency, etc.)
        if is_benchmark or not has_tools:
            for phrase in FORBIDDEN_BENCHMARK_PHRASES:
                check_and_add(phrase, "Benchmark forbidden term")

        # Check unobserved pairs restrictions (unsuitable, impossible, etc.)
        if is_unobserved or not has_tools:
            for phrase in FORBIDDEN_UNOBSERVED_PHRASES:
                check_and_add(phrase, "Unobserved scenario forbidden term")

        # Check any explicitly supplied patterns
        if extra_forbidden:
            for phrase in extra_forbidden:
                check_and_add(phrase, "Explicit forbidden term")

        return list(dict.fromkeys(found))

    def validate(
        self,
        text: str,
        tool_results: List[Dict[str, Any]],
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        user_message: Optional[str] = None,
        margin_status: Optional[str] = None,
        is_tier_b: bool = False,
        extra_forbidden: Optional[List[str]] = None,
    ) -> ValidationResult:
        """Execute full post-processing validation on the candidate LLM response."""
        # 1. Check forbidden phrases
        forbidden = self.check_forbidden_phrases(
            text=text,
            tool_results=tool_results,
            margin_status=margin_status,
            is_tier_b=is_tier_b,
            extra_forbidden=extra_forbidden,
        )


        # 2. Extract numbers from response
        extracted = extract_numbers_from_text(text, ignore_list_markers=True)
        extracted_strings = [token for token, _ in extracted]

        # 3. Collect permitted numbers
        permitted = self.collect_permitted_numbers(
            tool_results=tool_results,
            tool_calls=tool_calls,
            user_message=user_message,
        )

        # 4. Check each extracted number against permitted numbers
        # Filtered Groundedness: ignore integers below 10, and ignore year-like numbers unless they match a year field
        year_fields = extract_year_fields_from_facts(tool_results)
        valid_found: List[str] = []
        mismatches: List[str] = []

        for token, val in extracted:
            if number_matches(val, permitted, rtol=self.rtol, atol=self.atol):
                valid_found.append(token)
            else:
                # Number did not match permitted numbers.
                # Filtered Groundedness rule: ignore integers below 10 and year-like numbers unless matching a year field
                if math.isclose(val, round(val), abs_tol=1e-5) and abs(val) < 10:
                    continue

                if math.isclose(val, round(val), abs_tol=1e-5) and 1900 <= val <= 2099:
                    if year_fields:
                        # Stated a year that contradicts observed year fields
                        mismatches.append(token)
                    else:
                        # No year fields in facts: ignore year-like number
                        continue
                else:
                    mismatches.append(token)

        # 5. Formulate result
        if forbidden:
            return ValidationResult(
                is_valid=False,
                extracted_numbers=extracted_strings,
                valid_numbers_found=valid_found,
                mismatches=mismatches,
                forbidden_phrases_found=forbidden,
                failure_reason=f"Forbidden phrases detected: {', '.join(forbidden)}",
            )

        if mismatches:
            return ValidationResult(
                is_valid=False,
                extracted_numbers=extracted_strings,
                valid_numbers_found=valid_found,
                mismatches=mismatches,
                forbidden_phrases_found=[],
                failure_reason=f"Ungrounded numbers found: {', '.join(mismatches)}",
            )

        return ValidationResult(
            is_valid=True,
            extracted_numbers=extracted_strings,
            valid_numbers_found=valid_found,
            mismatches=[],
            forbidden_phrases_found=[],
            failure_reason=None,
        )
