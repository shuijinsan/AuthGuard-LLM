import unittest
import hmac
import hashlib

from integrity_lab import app, challenges, USER_KEYS


class IntegrityTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        challenges.clear()

    
    def test_replay_still_rejected(self):
        payload = self.create_auth()

        first = self.client.post("/verify", json=payload)
        second = self.client.post("/verify", json=payload)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 401)


    def create_auth(self):
        response = self.client.get("/challenge/alice")
        nonce = response.get_json()["nonce"]

        message = f"login:alice:{nonce}".encode("utf-8")

        mac = hmac.new(
            USER_KEYS["alice"],
            message,
            hashlib.sha256
        ).hexdigest()

        return {
            "username": "alice",
            "nonce": nonce,
            "mac": mac
        }

    def test_valid_authentication(self):
        payload = self.create_auth()

        response = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.get_json()["authenticated"]
        )

    def test_tampered_mac_rejected(self):
        payload = self.create_auth()

        # 修改 MAC 的第一个字符
        first = payload["mac"][0]
        replacement = "0" if first != "0" else "1"
        payload["mac"] = replacement + payload["mac"][1:]

        response = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(response.status_code, 401)
        self.assertFalse(
            response.get_json()["authenticated"]
        )

    def test_bad_mac_does_not_consume_nonce(self):
        payload = self.create_auth()
        valid_mac = payload["mac"]

        payload["mac"] = "invalid_mac"

        first = self.client.post(
            "/verify",
            json=payload
        )

        payload["mac"] = valid_mac

        second = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(first.status_code, 401)
        self.assertEqual(second.status_code, 200)


if __name__ == "__main__":
    unittest.main()

