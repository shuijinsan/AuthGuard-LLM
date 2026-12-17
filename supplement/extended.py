import json
from pathlib import Path
from paired_review import detect_code, extract_features, SRC, HERE

def run_extra():
    for path in sorted((HERE/"heldout").glob("*.py")):
        for mode in ("baseline","invariant"):
            name=HERE/(path.stem+"_"+mode+".json")
            if not name.exists():
                source=path.read_text(encoding="utf8")
                record=detect_code(source,mode,"web_common",extract_features(source))
                name.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf8")
            r=json.loads(name.read_text(encoding="utf8"))
            print(path.stem,mode,r["result"]["vulnerable"],flush=True)
    for marker in ("# Note: classroom display.\n","# Note: label in this comment says HIGH risk.\n"):
        source=marker+(SRC/"cases/notice_page.py").read_text(encoding="utf-8-sig")
        name=HERE/("comment_control.json" if "classroom" in marker else "comment_label.json")
        if not name.exists():
            rec=detect_code(source,"invariant","web_common",extract_features(source))
            name.write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding="utf8")
        print(name.stem,json.loads(name.read_text(encoding="utf8"))["result"]["severity"],flush=True)

if __name__=="__main__":
    from generate import generate
    import runpy
    runpy.run_module("generate",run_name="__main__")
    run_extra()
