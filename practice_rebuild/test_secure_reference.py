import hashlib
import hmac
import unittest
from unittest.mock import patch

import secure_reference as target

class SecureReferenceTests(unittest.TestCase):
    def setUp(self):
        target.challenges.clear()
        self.client = target.app.test_client()

    def payload(self, username="alice"):
        response = self.client.get(f"/challenge/{username}")
        self.assertEqual(response.status_code, 200)
        nonce = response.get_json()["nonce"]
        mac = target.make_mac(target.USER_KEYS[username], username, nonce)
        return {"username": username, "nonce": nonce, "mac": mac}

    def test_valid_alice(self):
        p = self.payload("alice")
        self.assertEqual(self.client.post("/verify", json=p).status_code, 200)

    def test_valid_bob(self):
        p = self.payload("bob")
        response = self.client.post("/verify", json=p)
        self.assertEqual(response.get_json()["user"], "bob")

    def test_replay_rejected(self):
        p = self.payload()
        self.assertEqual(self.client.post("/verify", json=p).status_code, 200)
        self.assertEqual(self.client.post("/verify", json=p).status_code, 401)

    def test_expired_nonce_rejected(self):
        with patch.object(target.time, "time", return_value=1000):
            p = self.payload()
        with patch.object(target.time, "time", return_value=1121):
            self.assertEqual(self.client.post("/verify", json=p).status_code, 401)

    def test_bad_mac_rejected_without_consumption(self):
        p = self.payload()
        modified = {**p, "mac": "0" * 64 if p["mac"] != "0" * 64 else "1" * 64}
        self.assertEqual(self.client.post("/verify", json=modified).status_code, 401)
        self.assertEqual(self.client.post("/verify", json=p).status_code, 200)

    def test_cross_user_identity_rejected(self):
        p = self.payload("alice")
        p["username"] = "bob"
        self.assertEqual(self.client.post("/verify", json=p).status_code, 401)

    def test_unknown_nonce_rejected(self):
        p = self.payload()
        p["nonce"] = "not-issued"
        self.assertEqual(self.client.post("/verify", json=p).status_code, 401)

    def test_missing_fields_rejected(self):
        self.assertEqual(self.client.post("/verify", json={"username":"alice"}).status_code, 400)

if __name__ == "__main__":
    unittest.main()
