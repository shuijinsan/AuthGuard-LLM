"""Exercise the original reference implementation and child-process validator."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "practice_rebuild"))
import secure_reference as ref
import validator

def check_consumption():
    total = Counter()
    for _ in range(20):
        with ref.app.test_client() as client:
            nonce = client.get("/challenge/alice").get_json()["nonce"]
        gate = Barrier(8)
        def check(_):
            with ref.app.test_client() as client:
                mac = ref.make_mac(ref.USER_KEYS["alice"], "alice", nonce)
                gate.wait(timeout=8)
                return client.post("/verify", json=dict(username="alice", nonce=nonce, mac=mac)).status_code
        with ThreadPoolExecutor(max_workers=8) as pool:
            result = Counter(pool.map(check, range(8)))
        assert result == {200: 1, 401: 7}, result
        total.update(result)
    print("Challenge consumption | 20 rounds x 8 clients")
    print(f"HTTP 200: {total[200]}   HTTP 401: {total[401]}   unique acceptance: 20/20")

def check_child():
    with TemporaryDirectory() as temp:
        base = Path(temp)
        candidate = base / "probe.py"
        candidate.write_text("def value(): return 4", encoding="utf8")
        (base / "test_probe.py").write_text(
            "import os, unittest\nfrom pathlib import Path\nimport probe\n"
            "class Probe(unittest.TestCase):\n"
            " def test_credentials(self): self.assertNotIn('DEEPSEEK_API_KEY', os.environ)\n"
            " def test_workdir(self): self.assertNotEqual(str(Path.cwd()), os.environ['PROBE_PARENT'])\n"
            " def test_import(self): self.assertEqual(probe.value(),4)\n", encoding="utf8")
        with patch.object(validator,"BASE_DIR",base), patch.dict(os.environ,DEEPSEEK_API_KEY="test-marker",PROBE_PARENT=str(base)):
            out = validator.validate_candidate(candidate,dict(module="probe",test_file="test_probe.py",expected_tests=3))
        assert out["success"], out["test_output"]
        print("Candidate process | key omitted, separate working directory, module import: 3/3")

if __name__ == "__main__":
    check_consumption()
    check_child()
