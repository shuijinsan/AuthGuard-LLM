"""Local review page for the payment view. Only reviewed bytes reach the test runner."""
import ast
from hashlib import sha256
import os
from pathlib import Path
import secrets
import subprocess
import sys
from flask import Blueprint, abort, render_template, request, session
from llm_detector import detect_code
from repair import repair_code
from feature_extractor import extract_features

bp=Blueprint("payment", __name__)
ROOT=Path(__file__).resolve().parents[1]
SUP=ROOT/"supplement"
SOURCE=next((ROOT/"practice_rebuild/results/repairs").glob("djangoat_pay_invariant*.py"))
APPROVED=SUP/"pay_candidate.py"
ISSUE="Check that the current user is authenticated before DELETE. Keep owner and route checks and successful owner deletion."
def digest(data): return sha256(data).hexdigest()

@bp.route("/payment-review",methods=["GET","POST"])
def page():
    csrf=session.setdefault("csrf",secrets.token_urlsafe(24))
    output=None
    source=SOURCE.read_text(encoding="utf8")
    folder=SUP/"web-runs"
    if request.method=="POST":
        if not secrets.compare_digest(request.form.get("csrf",""),csrf): abort(403)
        action=request.form.get("action")
        try:
            if action=="detect":
                r=detect_code(source,"invariant","access_control",extract_features(source))
                output=r["result"]["reason"]
            elif action=="generate":
                candidate=repair_code(source,"invariant","access_control",ISSUE)["fixed_code"]
                data=candidate.encode("utf8")
                folder.mkdir(exist_ok=True)
                key=digest(data)
                (folder/(key+".py")).write_bytes(data)
                session["candidate"]=key
                output="候选摘要 "+key+"\n"+candidate
            elif action=="archive":
                session["candidate"]=digest(APPROVED.read_bytes())
                output="已选择归档支付候选。"
            elif action=="verify":
                key=session.get("candidate")
                if not key: raise ValueError("请先生成或选择候选。")
                reviewed=(SUP/"reviewed.sha256").read_text().strip()
                file=APPROVED if key==reviewed else folder/(key+".py")
                data=file.read_bytes()
                if digest(data)!=key: raise ValueError("候选摘要已改变。")
                ast.parse(data)
                if key!=reviewed:
                    output="语法通过。候选尚待代码审阅，行为测试未执行。"
                else:
                    env=os.environ.copy()
                    env.pop("DEEPSEEK_API_KEY",None)
                    run=subprocess.run([sys.executable,str(ROOT/"practice_rebuild/external_repair_eval/test_repair.py"),
                           "--case","pay","--candidate",str(file)],capture_output=True,text=True,timeout=30,env=env)
                    output=f"语法通过。行为测试退出码 {run.returncode}\n"+run.stdout+run.stderr
            else: abort(400)
        except (ValueError,SyntaxError,RuntimeError,OSError,subprocess.TimeoutExpired) as exc:
            output=f"操作未完成：{exc.__class__.__name__}"
    return render_template("payment_review.html",csrf=csrf,output=output)
