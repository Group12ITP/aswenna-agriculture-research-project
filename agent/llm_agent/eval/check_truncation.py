import glob
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

files = sorted(glob.glob("agent/llm_agent/eval/turn_cache_full_q*.json"))
print(f"Found {len(files)} turn cache files.")

terminal_endings = (
    ".", "!", "?", '"', "'", ":", "]", "}", ")",
    "වේ.", "නැත.", "නොවේ.", "යි.", "ලැබේ.", "ගන්න.", "සලකන්න."
)

truncated = []
completed = []

for f in files:
    with open(f, "r", encoding="utf-8") as fp:
        d = json.load(fp)
    ans = d.get("final_answer", "").strip()
    qid = d.get("query_id")
    cat = d.get("category")
    is_term = ans.endswith(terminal_endings)
    if not ans or is_term:
        completed.append(qid)
    else:
        truncated.append((qid, cat, ans[-60:]))

print(f"Total Answers Evaluated: {len(files)}")
print(f"Answers Truncated by max_tokens (limit=160): {len(truncated)} / {len(files)} ({len(truncated)/max(1, len(files))*100:.1f}%)")
print("\nSample Truncated Answers:")
for qid, cat, tail in truncated:
    print(f"  [{qid}] ({cat}): ...{tail}")
