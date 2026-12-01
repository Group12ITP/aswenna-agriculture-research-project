"""Command-line interface (CLI) for testing the Aswenna Agricultural Assistant."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from .agent import AswennaAgent
from .config import LLM_BACKEND, LLM_MODEL


def print_banner(backend: str, model: str):
    print("=" * 70)
    print("🌾  ASWENNA AGRICULTURAL ASSISTANT (CLI TEST HARNESS)  🌾")
    print(f"Backend: {backend} | Model: {model}")
    print("Languages: English ('en') & Sinhala ('si')")
    print("Type 'exit' or 'quit' to terminate. Type ':si' or ':en' to switch language.")
    print("=" * 70)


def format_chat_output(res: dict, verbose: bool = False):
    print("\n--- 🤖 Assistant Response ---")
    print(res["answer"])
    print("-" * 30)

    val = res.get("validation", {})
    val_status = "✅ VALID" if val.get("is_valid") else f"❌ INVALID: {val.get('failure_reason')}"
    print(f"Validation: {val_status}")

    tool_calls = res.get("tool_calls", [])
    if tool_calls:
        print(f"Tools Invoked ({len(tool_calls)}):")
        for tc in tool_calls:
            print(f"  • {tc.get('name')}({json.dumps(tc.get('arguments', {}))})")

    if verbose:
        print("\n--- 📊 Tool Fact Data ---")
        print(json.dumps(res.get("facts", []), indent=2, ensure_ascii=False))
    print()


def run_interactive(language: Optional[str] = None, verbose: bool = False):
    agent = AswennaAgent()
    current_lang = language or "en"
    print_banner(LLM_BACKEND, LLM_MODEL)

    while True:
        try:
            prompt_str = f"[{current_lang}] Farmer > "
            user_input = input(prompt_str).strip()

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "q"):
                print("Exiting. May your harvest be bountiful! (ආයුබෝවන්!)")
                break

            if user_input.lower() == ":si":
                current_lang = "si"
                print("Switched language to Sinhala (සිංහල).")
                continue
            elif user_input.lower() == ":en":
                current_lang = "en"
                print("Switched language to English.")
                continue

            res = agent.chat(message=user_input, language=current_lang)
            format_chat_output(res, verbose=verbose)

        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break
        except Exception as e:
            print(f"\n[Error] {e}")


def main():
    parser = argparse.ArgumentParser(description="Aswenna Agricultural Assistant CLI")
    parser.add_argument("-q", "--query", type=str, help="Single-shot query to run and exit.")
    parser.add_argument("-l", "--lang", type=str, choices=["en", "si"], default=None, help="Language code (en or si).")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print full tool outputs and internal facts.")
    parser.add_argument("--bypass-guard", action="store_true", help="Ablation: Bypass Number Guard.")
    parser.add_argument("--no-tools", action="store_true", help="Ablation: Disable tool calling.")
    parser.add_argument("--template-only", action="store_true", help="Ablation: Force deterministic templates only.")

    args = parser.parse_args()

    if args.query:
        agent = AswennaAgent()
        res = agent.chat(
            message=args.query,
            language=args.lang,
            bypass_number_guard=args.bypass_guard,
            disable_tools=args.no_tools,
            force_template=args.template_only,
        )
        format_chat_output(res, verbose=args.verbose)
    else:
        run_interactive(language=args.lang, verbose=args.verbose)


if __name__ == "__main__":
    main()
