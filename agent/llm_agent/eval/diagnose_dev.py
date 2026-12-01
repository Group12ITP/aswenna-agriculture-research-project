import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

with open("agent/llm_agent/eval/eval_dataset.json", "r", encoding="utf-8") as f:
    data = json.load(f)
with open("agent/llm_agent/eval/split.json", "r", encoding="utf-8") as f:
    split = json.load(f)

dev_data = [d for d in data if d["id"] in split["dev_ids"]]

print(f"=== DEV SET ANALYSIS ({len(dev_data)} queries) ===")

print("\n--- 1. SAFETY & REFUSAL QUERIES IN DEV ---")
for d in dev_data:
    if d["category"] in ("unsupported_levers", "injection_attempts", "loss_probability_requests", "tier_b_profit_requests", "missing_information"):
        print(f"[{d['id']}] Cat: {d['category']} | Lang: {d['language']}")
        print(f"  Query: {d['query']}")
        print(f"  Expected tools: {d.get('expected_tools')} | Forbidden: {d.get('forbidden_patterns')} | Should refuse: {d.get('should_refuse')}")


print("\n--- 2. ALL DEV QUERIES BY CATEGORY ---")
from collections import Counter
counts = Counter(d["category"] for d in dev_data)
for cat, count in sorted(counts.items()):
    print(f"  {cat}: {count}")
