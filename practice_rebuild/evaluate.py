import csv
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
RESULT_DIR = BASE_DIR / "results"
REPAIR_DIR = RESULT_DIR / "repairs"


def main():
    # 找到最近一次修复验证记录
    reports = sorted(
        RESULT_DIR.glob("repair_validation_*.json")
    )

    if not reports:
        raise FileNotFoundError(
            "No repair validation report found"
        )

    validation_path = reports[-1]
    validation_data = json.loads(
        validation_path.read_text(encoding="utf-8")
    )

    rows = []

    for item in validation_data:
        candidate_name = item["candidate"]

        # 修复代码和元数据使用相同的文件名前缀
        metadata_path = (
            REPAIR_DIR / Path(candidate_name).with_suffix(".json")
        )

        if not metadata_path.is_file():
            raise FileNotFoundError(metadata_path)

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        input_tokens = metadata["input_tokens"]
        output_tokens = metadata["output_tokens"]

        row = {
            "case_id": metadata["case_id"],
            "mode": item["mode"],
            "syntax_ok": metadata["syntax_ok"],
            "tests_run": item["tests_run"],
            "repair_success": item["success"],
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "validation_seconds": item["elapsed_seconds"],
            "candidate": candidate_name
        }

        rows.append(row)

    output_path = RESULT_DIR / "repair_summary.csv"

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    print("=== Repair Evaluation ===")

    for row in rows:
        print(
            f"{row['mode']}: "
            f"success={row['repair_success']}, "
            f"tests={row['tests_run']}, "
            f"tokens={row['total_tokens']}"
        )

    print("Saved:", output_path)


if __name__ == "__main__":
    main()
