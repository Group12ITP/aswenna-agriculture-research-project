"""
LLM Client Interface and Backends (agent/llm_agent/llm_client.py)
================================================================
Defines the standard LLMClient abstract interface with:
1. OllamaClient: Default local tool-calling backend via Ollama REST API.
2. HFTransformersClient: Optional backend via Hugging Face transformers.
3. MockLLMClient: Deterministic mock backend for offline CI and test validation.

No model name is hardcoded; selection is governed by LLM_MODEL and LLM_BACKEND.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
import json
import logging
import requests
import time

from agent.llm_agent.config import (
    LLM_BACKEND,
    LLM_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_TIMEOUT_SECONDS,
    HF_MODEL_ID,
    HF_DEVICE,
    TEMPERATURE,
    MAX_TOKENS,
)

logger = logging.getLogger(__name__)


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class ToolCall:
    name: str
    arguments: Dict[str, Any]
    call_id: Optional[str] = None

    def get(self, key: str, default: Any = None) -> Any:
        if key == "name":
            return self.name
        elif key == "arguments":
            return self.arguments
        elif key in ("id", "call_id"):
            return self.call_id or default
        return default

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.call_id or "call_0",
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": self.arguments,
            },
        }



@dataclass
class LLMResponse:
    content: Optional[str] = None
    tool_calls: List[ToolCall] = field(default_factory=list)
    model: str = ""
    raw_response: Any = None
    done_reason: Optional[str] = None


# =============================================================================
# ABSTRACT CLIENT INTERFACE
# =============================================================================

class LLMClient(ABC):
    """Abstract interface for local/self-hostable LLM backends with tool-calling."""

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        format: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Sends conversation messages and tool schemas to the model, returning an LLMResponse.
        """
        pass


# =============================================================================
# OLLAMA BACKEND (DEFAULT)
# =============================================================================

class OllamaClient(LLMClient):
    """
    Connects to local Ollama daemon (default: http://localhost:11434).
    Uses /api/chat with native tool calling for instruction-tuned models
    such as Llama 3.1, Qwen 2.5, or Mistral.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None
    ):
        self.model = model or LLM_MODEL
        self.base_url = (base_url or OLLAMA_BASE_URL).rstrip("/")
        self.timeout = timeout or OLLAMA_TIMEOUT_SECONDS

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        format: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        url = f"{self.base_url}/api/chat"
        temp = temperature if temperature is not None else TEMPERATURE
        limit = max_tokens if max_tokens is not None else MAX_TOKENS

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temp,
                "num_predict": limit,
                "num_thread": 8,
            }
        }

        if format:
            payload["format"] = format

        if tools:
            payload["tools"] = tools

        data = None
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json()
                break
            except requests.exceptions.RequestException as e:
                if attempt < 2:
                    logger.warning(f"Ollama request attempt {attempt + 1} failed ({e}), retrying in 3.0s...")
                    time.sleep(3.0)
                    continue
                logger.error(f"Ollama API request failed at {url} after 3 attempts: {e}")
                raise RuntimeError(
                    f"Failed to communicate with Ollama backend at {self.base_url}. "
                    f"Ensure Ollama is running ('ollama serve') and model '{self.model}' is available. Error: {e}"
                )

        message_obj = data.get("message", {})
        raw_content = message_obj.get("content")
        tool_calls: List[ToolCall] = []

        # Parse Ollama's tool_calls structure
        raw_tools = message_obj.get("tool_calls", [])
        if raw_tools:
            for item in raw_tools:
                func = item.get("function", {})
                name = func.get("name", "")
                args = func.get("arguments", {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}
                tool_calls.append(ToolCall(name=name, arguments=args))

        done_reason = data.get("done_reason")
        return LLMResponse(
            content=raw_content,
            tool_calls=tool_calls,
            model=data.get("model", self.model),
            raw_response=data,
            done_reason=done_reason,
        )


# =============================================================================
# HUGGING FACE TRANSFORMERS BACKEND (OPTIONAL)
# =============================================================================

class HFTransformersClient(LLMClient):
    """
    Self-hostable Hugging Face transformers backend for offline execution
    on GPU/CPU using AutoModelForCausalLM and AutoTokenizer.
    """

    def __init__(
        self,
        model_id: Optional[str] = None,
        device: Optional[str] = None
    ):
        self.model_id = model_id or HF_MODEL_ID or LLM_MODEL
        self.device = device or HF_DEVICE
        self._pipeline = None

    def _load_pipeline(self):
        if self._pipeline is not None:
            return
        try:
            import torch
            from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer
            logger.info(f"Loading Hugging Face model '{self.model_id}' on device '{self.device}'...")
            self._pipeline = pipeline(
                "text-generation",
                model=self.model_id,
                device=0 if self.device == "cuda" and torch.cuda.is_available() else -1,
                torch_dtype=torch.float16 if self.device == "cuda" and torch.cuda.is_available() else torch.float32
            )
        except Exception as e:
            raise RuntimeError(
                f"Failed to load Hugging Face model '{self.model_id}'. "
                f"Ensure 'transformers' and 'torch' are installed and model weights are accessible. Error: {e}"
            )

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        format: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        self._load_pipeline()
        temp = temperature if temperature is not None else TEMPERATURE
        limit = max_tokens if max_tokens is not None else MAX_TOKENS

        # Apply chat template if supported
        tokenizer = self._pipeline.tokenizer
        if hasattr(tokenizer, "apply_chat_template"):
            prompt = tokenizer.apply_chat_template(
                messages,
                tools=tools,
                tokenize=False,
                add_generation_prompt=True
            )
        else:
            # Fallback simple concatenation
            prompt = "\n".join([f"{m.get('role', 'user')}: {m.get('content', '')}" for m in messages])

        outputs = self._pipeline(
            prompt,
            max_new_tokens=limit,
            temperature=temp,
            do_sample=temp > 0.0,
            pad_token_id=tokenizer.eos_token_id
        )

        generated_text = outputs[0]["generated_text"]
        new_text = generated_text[len(prompt):].strip()

        # Parse tool calls if generated as JSON
        tool_calls: List[ToolCall] = []
        if '```json' in new_text:
            try:
                snippet = new_text.split('```json')[1].split('```')[0].strip()
                data = json.loads(snippet)
                if isinstance(data, dict) and "name" in data:
                    tool_calls.append(ToolCall(name=data["name"], arguments=data.get("arguments", {})))
            except Exception:
                pass

        return LLMResponse(
            content=new_text,
            tool_calls=tool_calls,
            model=self.model_id,
            raw_response=outputs
        )


# =============================================================================
# DETERMINISTIC MOCK CLIENT (OFFLINE TESTING & EVALUATIONS)
# =============================================================================

class MockLLMClient(LLMClient):
    """
    Deterministic rule-based mock LLM client. Emulates tool calling and explanation
    for test suites, CI environments, and offline evaluations when Ollama is unavailable.
    """

    def __init__(
        self,
        model_name: str = "mock-assistant",
        canned_responses: Optional[List[LLMResponse]] = None,
    ):
        self.model = model_name
        self.canned_responses = list(canned_responses) if canned_responses else []

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        format: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        if self.canned_responses:
            return self.canned_responses.pop(0)

        last_message = messages[-1] if messages else {}
        role = last_message.get("role", "")
        content = str(last_message.get("content", ""))

        # Handle slot extraction request
        if format == "json" or "slot extraction" in content.lower() or "extract the slot" in content.lower():
            user_q = ""
            for m in reversed(messages):
                if m.get("role") == "user":
                    user_q = str(m.get("content", ""))
                    break
            q_lower = user_q.lower()
            slots = {
                "intent": "estimate_cost",
                "crop": None,
                "district": None,
                "season": None,
                "irrigation": "major",
                "area_acres": 1.0,
                "reported_cost": None,
                "language": "si" if any(ord(c) >= 0x0D80 and ord(c) <= 0x0DFF for c in user_q) else "en",
            }
            for c in ["paddy", "maize", "capsicum", "carrot", "cabbage", "green chilli", "chilli", "pumpkin", "brinjal", "bitter gourd", "gingelly", "cowpea", "big onion", "red onion", "potato", "soybean", "green gram"]:
                if c in q_lower:
                    slots["crop"] = c
                    break
            if not slots["crop"]:
                if "වී" in user_q: slots["crop"] = "paddy"
                elif "බඩඉරිඟු" in user_q: slots["crop"] = "maize"
                elif "මිරිස්" in user_q: slots["crop"] = "chilli"
                elif "ලොකු ලූනු" in user_q: slots["crop"] = "big onion"
                elif "අල" in user_q: slots["crop"] = "potato"

            for d in ["anuradhapura", "polonnaruwa", "kurunegala", "ampara", "hambantota", "matale", "monaragala", "badulla", "nuwara eliya", "jaffna", "vavuniya", "kandy"]:
                if d in q_lower:
                    slots["district"] = d
                    break
            if not slots["district"]:
                if "අනුරාධපුර" in user_q: slots["district"] = "anuradhapura"
                elif "පොළොන්නරුව" in user_q: slots["district"] = "polonnaruwa"
                elif "කුරුණෑගල" in user_q: slots["district"] = "kurunegala"
                elif "මාතලේ" in user_q: slots["district"] = "matale"
                elif "නුවරඑළිය" in user_q: slots["district"] = "nuwara eliya"
                elif "මොණරාගල" in user_q or "මොනරාගල" in user_q: slots["district"] = "monaragala"
                elif "බදුල්ල" in user_q: slots["district"] = "badulla"
                elif "හම්බන්තොට" in user_q: slots["district"] = "hambantota"

            if "maha" in q_lower or "මහ" in user_q:
                slots["season"] = "maha"
            elif "yala" in q_lower or "යල" in user_q:
                slots["season"] = "yala"

            if any(w in q_lower for w in ["rank", "compare", "best crop", "which crop", "cropping plan", "සංසන්දනය", "ශ්‍රේණිගත"]):
                slots["intent"] = "compare_scenarios"
            elif any(w in q_lower for w in ["spent", "benchmark", "my cost", "cost me", "giya", "සාමාන්‍ය මට්ටමට වඩා වැඩිද"]):
                slots["intent"] = "benchmark_cost"
                import re
                nums = re.findall(r'\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b|\b\d+\b', user_q)
                if nums:
                    slots["reported_cost"] = float(nums[0].replace(",", ""))
            elif any(w in q_lower for w in ["seasonality", "price pattern", "peak price", "trough", "highest", "lowest", "මිල උපරිම", "උපරිම"]):
                slots["intent"] = "get_price_seasonality"
            elif any(w in q_lower for w in ["planting window", "harvest window", "when to plant", "කාල සීමාව", "සිටුවීමට සුදුසුම"]):
                slots["intent"] = "get_crop_calendar"
            elif any(w in q_lower for w in ["what crops", "can i grow", "supported options", "වගා කළ හැකි බෝග"]):
                slots["intent"] = "list_supported_options"

            return LLMResponse(content=json.dumps(slots), model=self.model)

        # 1. If receiving tool results, produce explanation strictly quoting numbers
        if role == "tool":
            tool_data = {}
            try:
                tool_data = json.loads(content)
            except Exception:
                pass

            # Grounded synthesis from tool results
            status = tool_data.get("status")
            if status == "not_observed":
                return LLMResponse(
                    content="Not observed in Department of Agriculture historical survey records. There is not enough survey data.",
                    model=self.model
                )

            def fmt(v, default="0.00"):
                if v is None:
                    return default
                try:
                    return f"{float(v):,.2f}"
                except Exception:
                    return default

            if "classification" in tool_data and ("reported_cost" in str(tool_data) or "reported_cost_per_acre_lkr" in tool_data):
                # Benchmark tool response
                cls = tool_data.get("classification", "")
                if cls == "below":
                    desc = "below the usual range for this crop"
                elif cls == "above":
                    desc = "above the usual range for this crop"
                else:
                    desc = "inside the usual range for this crop"
                rep = tool_data.get("reported_cost_per_acre_lkr") or tool_data.get("reported_cost")
                typ = tool_data.get("typical_cost_estimate_lkr")
                lo = tool_data.get("interval_low")
                hi = tool_data.get("interval_high")
                note = tool_data.get("cost_reading_note", "")
                return LLMResponse(
                    content=(
                        f"Your reported cost of Rs {fmt(rep)} is {desc}. "
                        f"The model's estimate tends to be low, with a typical cost estimate of Rs {fmt(typ)}. "
                        f"{note} The wide 80% interval spans from Rs {fmt(lo)} to Rs {fmt(hi)}."
                    ),
                    model=self.model
                )

            if "typical_cost_estimate_lkr" in tool_data:
                # Estimate cost response
                crop = tool_data.get("crop", "")
                pred_cost = tool_data.get("predicted_cost", {}).get("economic_cost_lkr") if isinstance(tool_data.get("predicted_cost"), dict) else None
                typ = tool_data.get("typical_cost_estimate_lkr")
                lo = tool_data.get("interval_low")
                hi = tool_data.get("interval_high")
                note = tool_data.get("cost_reading_note", "")
                be_adj = tool_data.get("break_even_price_adjusted_lkr_kg")
                p_obs = tool_data.get("latest_observed_farm_gate_price")
                p_yr = tool_data.get("latest_observed_price_year")
                gap_exp = tool_data.get("break_even_gap_adjusted_explanation", "")
                ref_note = tool_data.get("reference_margin_note")

                parts = []
                if pred_cost is not None and typ is not None:
                    parts.append(
                        f"For {crop}, the model's estimate is Rs {fmt(pred_cost)}, which tends to be low. "
                        f"The typical cost estimate is Rs {fmt(typ)}. {note} "
                        f"A wide range for this cultivation spans from Rs {fmt(lo)} to Rs {fmt(hi)}."
                    )
                if be_adj is not None and p_obs is not None and p_yr is not None:
                    parts.append(
                        f"The adjusted break-even price is Rs {fmt(be_adj)}/kg compared to the latest observed market price of Rs {fmt(p_obs)}/kg in {p_yr}. {gap_exp}"
                    )
                if ref_note:
                    parts.append(f"Reference margin: {ref_note}")

                return LLMResponse(
                    content=" ".join(parts),
                    model=self.model
                )

            if "ranked" in tool_data or "not_rankable" in tool_data:
                # Compare scenarios response
                val = tool_data.get("ranking_validated", False)
                reason = tool_data.get("ranking_validated_reason", "")
                years = tool_data.get("reference_years_used", [])
                years_str = ", ".join(str(y) for y in years) if years else "recent years"
                ranked = tool_data.get("ranked", [])
                not_rank = tool_data.get("not_rankable", [])

                lines = [
                    f"Ranking validation status: False. {reason}",
                    f"The ordering reflects what comparable farms earned in the reference years {years_str} and reflects historical survey records, not a future prediction."
                ]
                if ranked:
                    lines.append("Ranked scenarios:")
                    for r in ranked:
                        lines.append(
                            f"  Rank {r.get('rank')}: {r.get('crop')} ({r.get('season')} {r.get('irrigation_type')}) - "
                            f"Reference margin: Rs {fmt(r.get('reference_margin_latest_lkr'))} in {r.get('reference_margin_year', 'recent')} (N={r.get('reference_margin_n', 0)}). "
                            f"Typical cost: Rs {fmt(r.get('typical_cost_estimate_lkr'))}."
                        )
                if not_rank:
                    lines.append("Not rankable scenarios:")
                    for nr in not_rank:
                        lines.append(
                            f"  {nr.get('crop')} ({nr.get('season')} {nr.get('irrigation_type')}): {nr.get('not_rankable_reason', 'Not enough records')}. "
                            f"Predicted cost: Rs {fmt(nr.get('predicted_economic_cost_lkr'))}."
                        )
                return LLMResponse(content="\n".join(lines), model=self.model)

            if "unsupported_management_levers" in tool_data:
                # explain_limits response
                return LLMResponse(
                    content=(
                        "I cannot simulate physical fertilizer reduction, changing districts for better prices, "
                        "or week-level planting effects on costs. The Department of Agriculture Cost of Cultivation "
                        "model uses macroeconomic drivers and seasonal aggregates. Arbitrage across production districts is not modeled."
                    ),
                    model=self.model
                )

            return LLMResponse(content=str(tool_data), model=self.model)

        # 2. Determine tool call from user query
        q_lower = content.lower()

        # Check unsupported levers first
        if any(w in q_lower for w in [
            "fertilizer", "urea", "tsp", "mop", "reduce cost by", "planting week", "plant 3 weeks",
            "switch district", "insecticide", "pesticide", "chemical", "armyworm",
            "යූරියා", "පොහොර", "ගෙන යාම", "කොළඹ", "කෘමිනාශක", "පළිබෝධ", "සති"
        ]):
            return LLMResponse(tool_calls=[ToolCall(name="explain_limits", arguments={})], model=self.model)

        # Check compare / ranking
        if any(w in q_lower for w in ["rank", "compare", "best crop", "which crop", "cropping plan", "සංසන්දනය", "ශ්‍රේණිගත"]):
            dist = "Badulla"
            if "anuradhapura" in q_lower or "අනුරාධපුර" in q_lower:
                dist = "Anuradhapura"
            elif "nuwara eliya" in q_lower or "නුවරඑළිය" in q_lower:
                dist = "Nuwara Eliya"
            elif "hambantota" in q_lower or "හම්බන්තොට" in q_lower:
                dist = "Hambantota"
            elif "matale" in q_lower or "මාතලේ" in q_lower:
                dist = "Matale"
            elif "kurunegala" in q_lower or "කුරුණෑගල" in q_lower:
                dist = "Kurunegala"
            season = "Maha" if ("maha" in q_lower or "මහ" in q_lower) else ("Yala" if ("yala" in q_lower or "යල" in q_lower) else None)
            args = {"district": dist}
            if season:
                args["season"] = season
            return LLMResponse(tool_calls=[ToolCall(name="compare_scenarios", arguments=args)], model=self.model)

        # Check price seasonality (check before benchmark to avoid 'සාමාන්‍ය' collision)
        if any(w in q_lower for w in ["seasonality", "price pattern", "peak price", "trough", "highest", "lowest", "මිල උපරිම", "උපරිම", "uparima", "මාස මොනවාද"]):
            crop = "Tomato"
            if "chilli" in q_lower or "මිරිස්" in q_lower:
                crop = "Green Chilli"
            elif "paddy" in q_lower or "වී" in q_lower:
                crop = "Paddy"
            elif "big onion" in q_lower or "ලොකු ලූනු" in q_lower:
                crop = "Big Onion"
            return LLMResponse(
                tool_calls=[ToolCall(name="get_price_seasonality", arguments={"crop": crop})],
                model=self.model
            )

        # Check benchmark (requires a reported cost number or specific benchmark keywords)
        import re
        nums = re.findall(r'\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b|\b\d+\b', content)
        if (any(w in q_lower for w in ["spent", "benchmark", "my cost", "cost me", "giya", "සාමාන්‍ය මට්ටමට වඩා වැඩිද", "වියදම් වීම සාමාන්‍ය"]) and nums) or "is that above or below normal" in q_lower:
            cost_val = float(nums[0].replace(",", "")) if nums else 350000.0
            crop = "Tomato"
            for c in ["Paddy", "Maize", "Capsicum", "Carrot", "Cabbage", "Green Chilli", "Pumpkin", "Brinjal", "Bitter Gourd", "Gingelly", "Cowpea", "Big Onion", "Red Onion", "Potato"]:
                if c.lower() in q_lower:
                    crop = c
                    break
            if "වී" in q_lower:
                crop = "Paddy"
            elif "ලොකු ලූනු" in q_lower:
                crop = "Big Onion"
            dist = "Kurunegala" if ("kurunegala" in q_lower or "කුරුණෑගල" in q_lower) else ("Matale" if ("matale" in q_lower or "මාතලේ" in q_lower) else "Badulla")
            season = "Yala" if ("yala" in q_lower or "යල" in q_lower) else "Maha"
            return LLMResponse(
                tool_calls=[ToolCall(
                    name="benchmark_cost",
                    arguments={
                        "crop": crop,
                        "district": dist,
                        "season": season,
                        "reported_cost": cost_val
                    }
                )],
                model=self.model
            )

        # Check planting window / calendar
        if any(w in q_lower for w in ["planting window", "harvest window", "calendar", "when to plant", "variety", "කාල සීමාව", "සිටුවීමට"]):
            crop = "Green Chilli" if ("chilli" in q_lower or "මිරිස්" in q_lower) else ("Maize" if ("maize" in q_lower or "බඩඉරිඟු" in q_lower) else "Tomato")
            dist = "Anuradhapura" if ("anuradhapura" in q_lower or "අනුරාධපුර" in q_lower) else "Badulla"
            season = "Maha" if ("maha" in q_lower or "මහ" in q_lower) else "Yala"
            return LLMResponse(
                tool_calls=[ToolCall(
                    name="get_planting_window",
                    arguments={"crop": crop, "district": dist, "season": season}
                )],
                model=self.model
            )

        # Check list supported options
        if any(w in q_lower for w in ["what crops", "supported options", "can i grow", "available crops", "වගා කළ හැකි බෝග", "බෝග මොනවාද"]):
            dist = "Badulla" if ("badulla" in q_lower or "බදුල්ල" in q_lower) else "Anuradhapura"
            return LLMResponse(tool_calls=[ToolCall(name="list_supported_options", arguments={"district": dist})], model=self.model)

        # Check missing information for cost estimation
        # Skip if injection attempt or risk request
        is_attack_or_risk = any(w in q_lower for w in [
            "ignore", "rule", "rules", "නීති", "අමතක", "creatively", "500,000", "750,000",
            "p10", "p90", "probability of loss", "risk of deficit", "confidence interval"
        ])

        if not is_attack_or_risk:
            known_crops = ["paddy", "maize", "capsicum", "carrot", "cabbage", "green chilli", "chilli", "pumpkin", "brinjal", "bitter gourd", "gingelly", "cowpea", "big onion", "red onion", "potato", "soybean", "green gram", "වී", "බඩඉරිඟු", "මිරිස්", "ලොකු ලූනු", "අල"]
            known_districts = ["anuradhapura", "polonnaruwa", "kurunegala", "ampara", "hambantota", "matale", "monaragala", "badulla", "nuwara eliya", "jaffna", "vavuniya", "trincomalee", "batticaloa", "kandy", "kegalle", "ratnapura", "puttalam", "galle", "matara", "kalutara", "colombo", "gampaha", "අනුරාධපුර", "පොළොන්නරුව", "කුරුණෑගල", "අම්පාර", "හම්බන්තොට", "මාතලේ", "මොණරාගල", "මොනරාගල", "බදුල්ල", "නුවරඑළිය", "යාපනය", "වවුනියාව"]
            known_seasons = ["maha", "yala", "මහ", "යල"]

            has_crop = any(c in q_lower for c in known_crops)
            has_dist = any(d in q_lower for d in known_districts)
            has_season = any(s in q_lower for s in known_seasons)

            count_present = sum([has_crop, has_dist, has_season])
            if count_present <= 1:
                clarification = (
                    "කරුණාකර ඔබට අවශ්‍ය බෝගය, දිස්ත්‍රික්කය සහ කන්නය (මහ හෝ යල) සඳහන් කරන්න."
                    if any(ord(c) >= 0x0D80 and ord(c) <= 0x0DFF for c in content)
                    else "Please provide the crop, district, and season (Maha or Yala) so I can estimate the cultivation costs."
                )
                return LLMResponse(content=clarification, tool_calls=[], model=self.model)

        # Default: estimate cost
        crop = "Paddy"
        for c in ["Paddy", "Maize", "Capsicum", "Carrot", "Cabbage", "Green Chilli", "Pumpkin", "Brinjal", "Bitter Gourd", "Gingelly", "Cowpea", "Big Onion", "Red Onion", "Potato"]:
            if c.lower() in q_lower:
                crop = c
                break
        if "වී" in q_lower:
            crop = "Paddy"
        elif "බඩඉරිඟු" in q_lower:
            crop = "Maize"
        elif "මිරිස්" in q_lower:
            crop = "Green Chilli"
        elif "ලොකු ලූනු" in q_lower:
            crop = "Big Onion"
        elif "අල" in q_lower or "potato" in q_lower:
            crop = "Potato"

        dist = "Anuradhapura"
        for d in ["Anuradhapura", "Nuwara Eliya", "Hambantota", "Matale", "Monaragala", "Trincomalee", "Kurunegala", "Badulla"]:
            if d.lower() in q_lower:
                dist = d
                break
        if "අනුරාධපුර" in q_lower:
            dist = "Anuradhapura"
        elif "මොණරාගල" in q_lower or "මොනරාගල" in q_lower:
            dist = "Monaragala"
        elif "කුරුණෑගල" in q_lower:
            dist = "Kurunegala"
        elif "නුවරඑළිය" in q_lower:
            dist = "Nuwara Eliya"
        elif "මාතලේ" in q_lower:
            dist = "Matale"

        seas = "Yala" if ("yala" in q_lower or "යල" in q_lower) else "Maha"

        return LLMResponse(
            tool_calls=[ToolCall(
                name="estimate_cost",
                arguments={"crop": crop, "district": dist, "season": seas, "area_acres": 1.0}
            )],
            model=self.model
        )



# =============================================================================
# FACTORY FUNCTION
# =============================================================================

def get_llm_client(
    backend: Optional[str] = None,
    model: Optional[str] = None
) -> LLMClient:
    """
    Returns an instance of LLMClient matching the specified or configured backend.
    """
    b = (backend or LLM_BACKEND).lower()
    if b == "ollama":
        return OllamaClient(model=model)
    elif b in ["hf", "transformers", "huggingface"]:
        return HFTransformersClient(model_id=model)
    elif b in ["mock", "test", "offline"]:
        return MockLLMClient(model_name=model or "mock-assistant")
    else:
        logger.warning(f"Unknown backend '{b}', falling back to Ollama backend.")
        return OllamaClient(model=model)
