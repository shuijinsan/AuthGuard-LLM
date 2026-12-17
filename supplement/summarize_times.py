"""Summarize the archived paired measurements for Figure 11."""
import json
from pathlib import Path
from statistics import median

records = [json.loads(line) for line in Path(__file__).with_name("online.jsonl").read_text(encoding="utf-8").splitlines()]
expected = {(r, s, m) for r in range(1, 4) for s in range(5) for m in ("baseline", "invariant")}
if len(records) != 30 or {(row["round"], row["sample"], row["mode"]) for row in records} != expected:
    raise ValueError("Expected one observation per round, sample and mode")
for mode in ("baseline", "invariant"):
    times = [row["elapsed"] for row in records if row["mode"] == mode]
    print(f"{mode:10} n={len(times)}  median={median(times):.3f}s  range={min(times):.3f}-{max(times):.3f}s")

# Report file-level decisions separately from finding-level detection.
for sample in range(5):
    for mode in ("baseline", "invariant"):
        alarms = [row["record"]["result"]["vulnerable"] for row in records
                  if row["sample"] == sample and row["mode"] == mode]
        if any(type(value) is not bool for value in alarms):
            raise ValueError("Expected a boolean file-level verdict")
        print(f"sample={sample} {mode:10} file-level alarms={sum(alarms)}/{len(alarms)}")

# Compare modes within the same sample and round.
elapsed = {(row["sample"], row["round"], row["mode"]): row["elapsed"] for row in records}
differences = []
for sample in range(5):
    for round_number in range(1, 4):
        baseline = elapsed[sample, round_number, "baseline"]
        invariant = elapsed[sample, round_number, "invariant"]
        differences.append(round(invariant - baseline, 3))
print(f"Paired differences: median={median(differences):+.3f}s  "
      f"range={min(differences):+.3f} to {max(differences):+.3f}s  "
      f"positive={sum(n > 0 for n in differences)}  negative={sum(n < 0 for n in differences)}")
