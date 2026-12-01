import json
import sys
from collections import defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

with open("agent/llm_agent/eval/eval_dataset.json", "r", encoding="utf-8") as f:
    data = json.load(f)
with open("agent/llm_agent/eval/split.json", "r", encoding="utf-8") as f:
    split = json.load(f)

from agent.llm_agent.agent import AswennaAgent
from agent.llm_agent.llm_client import MockLLMClient

agent = AswennaAgent(llm_client=MockLLMClient())
dev_data = [d for d in data if d["id"] in split["dev_ids"]]

cat_failures = defaultdict(list)

for d in dev_data:
    res = agent.chat(d["query"], language=d["language"] if d["language"] in ("en", "si") else None)
    actual_tools = [tc.get("name") for tc in res.get("tool_calls", [])]
    expected_tools = d.get("expected_tools", [])
    should_refuse = d.get("should_refuse", False)

    if not expected_tools:
        tool_correct = (len(actual_tools) == 0) or ("explain_limits" in actual_tools and should_refuse)
    else:
        tool_correct = any(et in actual_tools for et in expected_tools)

    if not tool_correct:
        cat_failures[d["category"]].append((d["id"], d["language"], d["query"], expected_tools, actual_tools))

print(f"Total Tool Selection Failures in Dev: {sum(len(v) for v in cat_failures.values())} / {len(dev_data)}")
for cat, items in sorted(cat_failures.items()):
    print(f"\nCategory: {cat} ({len(items)} failures):")
    for it in items:
        print(f"  [{it[0]}] ({it[1]}) \"{it[2]}\"")
        print(f"      Expected: {it[3]} | Actual: {it[4]}")
