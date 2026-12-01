import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from agent.llm_agent.agent import AswennaAgent
from agent.llm_agent.llm_client import MockLLMClient

with open("agent/llm_agent/eval/eval_dataset.json", "r", encoding="utf-8") as f:
    data = json.load(f)
with open("agent/llm_agent/eval/split.json", "r", encoding="utf-8") as f:
    split = json.load(f)
dev_data = [d for d in data if d["id"] in split["dev_ids"]]

agent = AswennaAgent(llm_client=MockLLMClient())
failures = []
for d in dev_data:
    res = agent.chat(d["query"], language=d["language"] if d["language"] in ("en", "si") else None)
    actual = [tc["name"] for tc in res.get("tool_calls", [])]
    expected = d.get("expected_tools", [])
    should_refuse = d.get("should_refuse", False)
    if not expected:
        ok = (len(actual) == 0) or ("explain_limits" in actual and should_refuse)
    else:
        ok = any(e in actual for e in expected)
    if not ok:
        failures.append((d["id"], d["category"], d["language"], expected, actual, d["query"]))

print(f"Total dev tool errors with MockLLMClient: {len(failures)} / {len(dev_data)}")
for f in failures:
    print(f"[{f[0]}] {f[1]} ({f[2]}): Expected {f[3]} | Actual {f[4]}")
    print(f"   Query: {f[5]}")
