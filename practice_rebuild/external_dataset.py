"""Offline dataset manifest loader and optional bounded DeepSeek evaluation.

Manifest is JSONL with case_id, code_path, profile, label (optional), source_dataset.
The vulnerability label is NOT sent to the model.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from llm_detector import read_source, run_detection
from profile_loader import profile_ids


def load_manifest(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    entries = []
    ids = set()
    for lineno, line in enumerate(manifest_path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"Row {lineno}: expected JSON object")
        case_id = row.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in ids:
            raise ValueError(f"Row {lineno}: missing/duplicate case_id")
        ids.add(case_id)
        profile = row.get("profile", "challenge_response")
        if profile not in profile_ids():
            raise ValueError(f"Row {lineno}: unknown profile {profile}")
        label = row.get("label", None)
        if label is not None and type(label) is not bool:
            raise ValueError(f"Row {lineno}: label must be true, false or null")
        code_path = row.get("code_path")
        if not isinstance(code_path, str) or not code_path.strip():
            raise ValueError(f"Row {lineno}: missing code_path")
        source = (manifest_path.parent / code_path).resolve()
        read_source(source)
        entries.append({
            "case_id": case_id,
            "code_path": source,
            "profile": profile,
            "label": label,
            "source_dataset": row.get("source_dataset", "unspecified"),
            "source_id": row.get("source_id", ""),
        })
    if not entries:
        raise ValueError("Manifest is empty")
    return entries


def confusion_matrix(rows):
    counts = Counter()
    for row in rows:
        if row.get("label") is None or row.get("predicted") is None:
            continue
        actual = row["label"]
        pred = row["predicted"]
        counts[(actual, pred)] += 1
    tp = counts[(True, True)]
    tn = counts[(False, False)]
    fp = counts[(False, True)]
    fn = counts[(True, False)]
    def ratio(n, d):
        return round(n / d, 4) if d else None
    precision = ratio(tp, tp+fp)
    recall = ratio(tp, tp+fn)
    f1 = ratio(2*tp, 2*tp+fp+fn)
    return {"TP": tp, "TN": tn, "FP": fp, "FN": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "labeled_evaluated": tp+tn+fp+fn}


def main(argv=None):
    parser = argparse.ArgumentParser(description="External dataset evaluation (source-only; no code execution)")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--mode", choices=["baseline", "invariant", "both"], default="both")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--run-api", action="store_true", help="Actually invoke paid model requests")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be positive")
    entries = load_manifest(args.manifest)
    selected = entries[:args.limit]
    modes = ["baseline", "invariant"] if args.mode == "both" else [args.mode]
    print(f"Loaded {len(entries)} manifest entries; selected {len(selected)}; modes={','.join(modes)}")
    for row in selected:
        print(f"{row['case_id']} | {row['profile']} | {row['source_dataset']} | {row['code_path'].name}")
    if not args.run_api:
        print("DRY RUN ONLY: no API calls, no accuracy claim")
        return
    directory = args.output_dir or Path(__file__).resolve().parent / "results" / "external"
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for item in selected:
        for mode in modes:
            try:
                result, report_file = run_detection(item["code_path"], mode, item["profile"], item["case_id"], directory)
                predicted = result["result"]["vulnerable"]
                reason = result["result"]["reason"]
                error = ""
                usage = result["usage"]
            except Exception as exc:
                predicted, reason, error, report_file = None, "", str(exc), ""
                usage = {}
            rows.append({
                "case_id": item["case_id"], "mode": mode,
                "source_dataset": item["source_dataset"],
                "source_id": item["source_id"], "profile": item["profile"],
                "label": item["label"], "predicted": predicted,
                "reason": reason, "error": error,
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
                "report_path": str(report_file),
            })
            output = directory / "external_detection_results.csv"
            with output.open("w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            print(f"{item['case_id']} {mode}: {predicted if error == '' else 'ERROR'}")
    for mode in modes:
        subset = [r for r in rows if r["mode"] == mode and not r["error"]]
        print(mode, json.dumps(confusion_matrix(subset), ensure_ascii=False))
    print("Saved:", output)


if __name__ == "__main__":
    main()
