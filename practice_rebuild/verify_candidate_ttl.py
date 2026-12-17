"""Check the TTL contract of the candidate supplied on the command line."""
import argparse
import hashlib
import hmac
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch


def check_age(module, age, expected):
    issued = 1000
    username = "alice"
    client = module.app.test_client()
    clock = SimpleNamespace(time=lambda: issued)
    with patch.object(module, "time", clock):
        challenge = client.get("/challenge/alice")
        assert challenge.status_code == 200, "Challenge issuance failed"
        nonce = challenge.get_json()["nonce"]
        message = f"login:{username}:{nonce}".encode()
        mac = hmac.new(module.USER_KEYS[username], message, hashlib.sha256).hexdigest()
        clock.time = lambda: issued + age
        response = client.post("/verify", json={"username": username, "nonce": nonce, "mac": mac})
        authenticated = response.get_json()["authenticated"]
        used = module.challenges[nonce]["used"]
        accepted = expected == 200
        passed = response.status_code == expected and authenticated is accepted and used is accepted
        print(f"age={age:4d}s  expected={expected}  actual={response.status_code}  "
              f"authenticated={authenticated!s:5}  used={used!s:5}  {'PASS' if passed else 'FAIL'}")
        return passed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    path = args.candidate.resolve(strict=True)
    spec = importlib.util.spec_from_file_location("ttl_candidate", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    print("Candidate:", path.name)
    print("SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    cases = [(-1, 401), (0, 200), (119, 200), (120, 200), (121, 401)]
    results = [check_age(module, age, expected) for age, expected in cases]
    print(f"TTL boundary checks: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
