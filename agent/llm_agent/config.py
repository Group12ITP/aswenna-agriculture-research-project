"""
Configuration and Environment Settings (agent/llm_agent/config.py)
==================================================================
Manages environment variables, LLM backend selection, model identifiers,
and system parameters for the Aswenna Conversational Assistant.
"""

import os
from pathlib import Path
from typing import Optional

# Root workspace directory
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
LLM_AGENT_DIR = Path(__file__).resolve().parent

# Backend selection: 'ollama' (default), 'hf' (Hugging Face transformers), or 'mock' (offline testing)
LLM_BACKEND: str = os.getenv("LLM_BACKEND", "ollama").lower()

# Model identifier (chosen by env var LLM_MODEL)
# Default for Ollama: 'llama3.1:8b' or any tool-calling capable model
LLM_MODEL: str = os.getenv("LLM_MODEL", "llama3.1:8b")

# Ollama REST API settings
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_TIMEOUT_SECONDS: float = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180.0"))

# Hugging Face transformers settings
HF_MODEL_ID: Optional[str] = os.getenv("HF_MODEL_ID", None)
HF_DEVICE: str = os.getenv("HF_DEVICE", "cpu")

# Generation parameters
TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "160"))


# Logging directory for conversation turn audits (JSONL)
LOG_DIR: Path = Path(os.getenv("LLM_LOG_DIR", str(LLM_AGENT_DIR / "logs")))
LOG_FILE: Path = LOG_DIR / "chat_turns.jsonl"

# Templates file path
TEMPLATES_PATH: Path = LLM_AGENT_DIR / "templates.json"

# Output schema path for ground truth definitions
OUTPUT_SCHEMA_PATH: Path = WORKSPACE_ROOT / "agent" / "optimizer" / "output_schema.json"

# Default interaction language ('en' or 'si')
DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "en")

# Alias for backwards compatibility
LOG_FILE_PATH: Path = LOG_FILE

