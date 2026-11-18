import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

labels_path = BASE_DIR / "case_labels.json"

labels = json.loads(
    labels_path.read_text(encoding="utf-8")
)

for case_id, info in labels.items():
    source_path = BASE_DIR / "cases" / f"{case_id}.py"

    if not source_path.exists():
        print(f"MISSING: {case_id}")
    else:
        print(
            f"OK: {case_id} | "
            f"{info['target_invariant']} | "
            f"vulnerable={info['target_vulnerable']}"
        )
