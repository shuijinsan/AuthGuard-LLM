"""Paired review of de-identified sources. Each row is a new provider call."""
import ast
import io
import json
import os
import random
import sys
import time
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "practice_rebuild"
sys.path.insert(0, str(SRC))
from llm_detector import detect_code
from feature_extractor import extract_features

def main():
    if not os.environ.get("DEEPSEEK_API_KEY"):
        print("DEEPSEEK_API_KEY unavailable in this terminal")
        return
    files = [SRC / "cases/catalog_lookup.py", ROOT / "evidence/djangoat-001-views.py",
             SRC / "cases/notice_page.py", SRC / "cases/runtime_info.py", ROOT / "evidence/benefits.py"]
    samples = []
    for file in files:
        raw = file.read_text(encoding="utf-8-sig")
        tokens = tokenize.generate_tokens(io.StringIO(raw).readline)
        source = tokenize.untokenize(t._replace(string="") if t.type == tokenize.COMMENT else t for t in tokens)
        ast.parse(source)
        samples.append(source)
    target = HERE / "online.jsonl"
    done = set()
    if target.exists():
        for line in target.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            done.add((r["round"],r["sample"],r["mode"]))
    jobs = [(r,i,m) for r in range(1,4) for i in range(5) for m in ("baseline","invariant")]
    random.Random(719).shuffle(jobs)
    for r,i,m in jobs:
        if (r,i,m) in done: continue
        start = time.perf_counter()
        result = detect_code(samples[i],m,"web_common",extract_features(samples[i]))
        row = dict(round=r,sample=i,mode=m,elapsed=round(time.perf_counter()-start,3),record=result)
        with target.open("a",encoding="utf8") as f:
            f.write(json.dumps(row,ensure_ascii=False)+"\n")
        print(r,i,m,row["elapsed"],flush=True)

if __name__ == "__main__":
    main()
