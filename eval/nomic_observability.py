import json
import math
from pathlib import Path
from collections import Counter

traces = {}

for line in Path("traces/nomic-live.jsonl").read_text(
    encoding="utf-8-sig"
).splitlines():
    t = json.loads(line)
    if t.get("embedding_model") == "nomic-embed-text":
        traces[t["trace_id"]] = t

rows = list(traces.values())

def percentile(values, p):
    values = sorted(values)
    return values[max(0, math.ceil(len(values)*p)-1)] if values else None

scores = [
    max(c["score"] for c in t["retrieved"])
    for t in rows if t.get("retrieved")
]

stages = {}

for t in rows:
    for stage, value in t.get("latency_ms", {}).items():
        if isinstance(value, (int, float)):
            stages.setdefault(stage, []).append(value)

result = {
    "model": "nomic-embed-text",
    "queries": len(rows),
    "top1_similarity": {
        "p50": percentile(scores, 0.5),
        "p95": percentile(scores, 0.95),
        "distribution": dict(Counter(
            str(round(math.floor(s*10)/10, 1)) for s in scores
        ))
    },
    "abstention_rate": sum(
        not t.get("response", {}).get("answered_from_context", False)
        for t in rows
    ) / len(rows),
    "cache_hit_rate": sum(
        t.get("cache") == "hit" for t in rows
    ) / len(rows),
    "injection_flags": sum(
        "inject" in json.dumps(t.get("guardrail_actions", [])).lower()
        for t in rows
    ),
    "stage_p95_ms": {
        k: percentile(v, 0.95) for k, v in stages.items()
    }
}

Path("eval/results/nomic-observability.json").write_text(
    json.dumps(result, indent=2), encoding="utf-8"
)

print(json.dumps(result, indent=2))
