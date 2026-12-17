import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "practice_rebuild"
OUT = ROOT / "evidence" / "baseline-web"
sys.path.insert(0, str(SRC))

from feature_extractor import extract_features
from llm_detector import MODEL, detect_code, read_source


SAMPLES = (
    SRC / "cases/catalog_lookup.py",
    ROOT / "evidence/djangoat-001-views.py",
    SRC / "cases/notice_page.py",
    SRC / "cases/runtime_info.py",
    ROOT / "evidence/benefits.py",
)


def main():
    # 先核对五份输入，避免跑到一半才发现样本路径错误。
    sources = [(path, read_source(path)) for path in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    elapsed = []

    for path, code in sources:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        target = OUT / f"{path.stem}.json"

        if target.exists():
            record = json.loads(target.read_text(encoding="utf-8"))
            if (record["sha256"], record["model_requested"]) != (digest, MODEL):
                raise ValueError(f"{path.name} 的文件或模型已变，请先归档旧记录。")
        else:
            start = perf_counter()
            features = extract_features(code)
            record = detect_code(
                code, mode="baseline", profile="web_common", features=features
            )
            record.update(
                file=path.name,
                sha256=digest,
                elapsed_seconds=round(perf_counter() - start, 3),
            )
            temporary = target.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temporary.replace(target)

        elapsed.append(record["elapsed_seconds"])
        result = record["result"]
        usage = record["usage"]
        print(f"\n{path.name} | {record['model_returned']} | "
              f"{record['elapsed_seconds']:.2f}s | "
              f"tokens={usage['input_tokens']}/{usage['output_tokens']}")
        print(f"  类型：{result['vulnerability_type']}　位置：{result['location']}")

    print(f"\n有效记录：{len(elapsed)}/{len(SAMPLES)}")
    print(f"检测耗时：中位数 {median(elapsed):.2f}s，"
          f"范围 {min(elapsed):.2f}–{max(elapsed):.2f}s")


if __name__ == "__main__":
    main()