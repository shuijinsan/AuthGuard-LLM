"""Generate reviewable patches; execution is a separate verification step."""
import json
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SRC=ROOT/"practice_rebuild"
sys.path.insert(0,str(SRC))
from repair import repair_code

def generate(name,source,profile,issue):
    out=HERE/(name+".json")
    if out.exists(): return
    result=repair_code(source,"invariant",profile,issue=issue)
    (HERE/(name+".py")).write_text(result["fixed_code"],encoding="utf8")
    result.pop("fixed_code")
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(name, result["model_returned"],flush=True)

if __name__=="__main__":
    prior=next((SRC/"results/repairs").glob("djangoat_pay_invariant*.py")).read_text(encoding="utf8")
    generate("pay_candidate",prior,"access_control","Keep signatures and authorization checks. user_pay must check is_authenticated explicitly before any deletion; in this Django version it is a boolean property. Preserve normal owner deletion and existing responses.")
    sources="\n".join((ROOT/"evidence"/p).read_text(encoding="utf-8-sig") for p in ("djangoat-001-views.py","benefits.py"))
    generate("web_helpers",sources,"web_common","Extract a standalone repaired module with exactly three helpers, no Django imports. lookup_title(connection, code) selects title from catalog by code using SQLite parameter binding, returns None if absent. render_notice(message) returns <p> containing escaped HTML text. backup_file(directory, filename) copies only a regular file whose resolved parent equals the resolved root, to a fresh server-generated filename in root, returning pathlib.Path. Paths outside the root raise ValueError. Preserve file bytes. No subprocess or shell. No module-level effects.")
