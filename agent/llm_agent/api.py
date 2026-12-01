"""FastAPI service for the Aswenna Agricultural Assistant.

Exposes:
- POST /agent/chat: {message, language, history} -> {answer, tool_calls, facts, validation}
- GET /agent/health: Health check and status
- GET /agent/info: Configuration and active LLM backend information
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .agent import AswennaAgent
from .config import LLM_BACKEND, LLM_MODEL, DEFAULT_LANGUAGE


app = FastAPI(
    title="Aswenna Agricultural Assistant API",
    description="Orchestrates crop cost, break-even, and scenario analysis for Sri Lankan smallholders.",
    version="1.0.0",
)

agent = AswennaAgent()


class ChatRequest(BaseModel):
    message: str = Field(..., description="Farmer's question or message in Sinhala or English.")
    language: Optional[str] = Field(None, description="Preferred language ('en' or 'si'). Auto-detected if omitted.")
    history: Optional[List[Dict[str, str]]] = Field(default=None, description="Optional previous conversation history.")
    bypass_number_guard: Optional[bool] = Field(False, description="Skip Number Guard (for ablation evaluation).")
    disable_tools: Optional[bool] = Field(False, description="Disable tool calling (for ablation evaluation).")
    force_template: Optional[bool] = Field(False, description="Force deterministic template output without LLM.")


class ChatResponse(BaseModel):
    answer: str
    tool_calls: List[Dict[str, Any]]
    facts: List[Dict[str, Any]]
    validation: Dict[str, Any]


@app.get("/agent/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "backend": LLM_BACKEND,
        "model": LLM_MODEL,
        "default_language": DEFAULT_LANGUAGE,
    }


@app.get("/agent/info")
def get_info() -> Dict[str, Any]:
    return {
        "service": "Aswenna Assistant",
        "description": "Explains agricultural economic models to Sri Lankan smallholders without inventing numbers.",
        "backend": LLM_BACKEND,
        "model": LLM_MODEL,
        "tools_supported": [
            "list_supported_options",
            "estimate_cost",
            "compare_scenarios",
            "benchmark_cost",
            "get_price_seasonality",
            "get_planting_window",
            "explain_limits",
        ],
    }


@app.post("/agent/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest) -> ChatResponse:
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        result = agent.chat(
            message=request.message,
            language=request.language,
            history=request.history,
            bypass_number_guard=request.bypass_number_guard or False,
            disable_tools=request.disable_tools or False,
            force_template=request.force_template or False,
        )
        return ChatResponse(
            answer=result["answer"],
            tool_calls=result["tool_calls"],
            facts=result["facts"],
            validation=result["validation"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")
