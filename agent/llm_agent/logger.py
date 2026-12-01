"""Turn logging for the LLM agent.

Logs each conversation turn as JSONL with:
- query
- tool calls
- tool outputs
- raw LLM answer
- validation result
- final answer
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import LOG_FILE_PATH


class TurnLogger:
    """Appends structured turn logs to a JSONL file."""

    def __init__(self, log_path: Optional[Path] = None):
        self.log_path = log_path or LOG_FILE_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_turn(
        self,
        query: str,
        language: str,
        history: Optional[List[Dict[str, str]]],
        tool_calls: List[Dict[str, Any]],
        tool_outputs: List[Dict[str, Any]],
        raw_llm_answer: str,
        validation_result: Dict[str, Any],
        final_answer: str,
        fallback_applied: bool = False,
        retried: bool = False,
        retry_raw_answer: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record a single chat turn to JSONL."""
        turn_data = {
            "turn_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "query": query,
            "language": language,
            "history": history or [],
            "tool_calls": tool_calls,
            "tool_outputs": tool_outputs,
            "raw_llm_answer": raw_llm_answer,
            "retried": retried,
            "retry_raw_answer": retry_raw_answer,
            "validation_result": validation_result,
            "fallback_applied": fallback_applied,
            "final_answer": final_answer,
        }

        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(turn_data, ensure_ascii=False) + "\n")
        except Exception as e:
            # Never crash user turn due to logger I/O error
            print(f"[TurnLogger Error] Failed to write log: {e}")

        return turn_data
