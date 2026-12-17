"""Check the review form, fresh-output gate, and an approved candidate with Flask."""
import sys
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"practice_rebuild"))
from web_app import app
with app.test_client() as client:
    assert client.get("/payment-review").status_code==200
    with client.session_transaction() as state: csrf=state["csrf"]
    def act(action):
        r=client.post("/payment-review",data=dict(action=action,csrf=csrf))
        assert r.status_code==200
        return r.get_data(as_text=True)
    assert client.post("/payment-review",data=dict(action="generate")).status_code==403
    with patch("payment_review.detect_code",return_value={"result":{"reason":"review fixture"}}):
        assert "review fixture" in act("detect")
    with patch("payment_review.repair_code",return_value={"fixed_code":"def status(): return True"}):
        assert "def status" in act("generate")
        assert "行为测试未执行" in act("verify")
    act("archive")
    assert "Ran 4 tests" in act("verify") and "退出码 0" in act("verify")
    print("Payment review page: GET, CSRF, detection display, generation, unreviewed gate, archived verification: PASS")
