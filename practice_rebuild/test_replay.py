import unittest
import hmac
import hashlib

from app import app, challenges, USER_KEYS


class ReplayTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        challenges.clear()

    
    def test_bad_mac_does_not_consume_nonce(self):
        challenge = self.client.get("/challenge/alice")
        nonce = challenge.get_json()["nonce"]

        bad_payload = self.make_response(nonce)
        bad_payload["mac"] = "0" * 64

        bad_response = self.client.post(
            "/verify",
            json=bad_payload
        )

        self.assertEqual(bad_response.status_code, 401)

        valid_payload = self.make_response(nonce)

        valid_response = self.client.post(
            "/verify",
            json=valid_payload
        )

        self.assertEqual(valid_response.status_code, 200)


    def make_response(self, nonce):
        username = "alice"
        message = f"login:{username}:{nonce}".encode("utf-8")

        mac = hmac.new(
            USER_KEYS[username],
            message,
            hashlib.sha256
        ).hexdigest()

        return {
            "username": username,
            "nonce": nonce,
            "mac": mac
        }

    def test_valid_authentication(self):
        challenge = self.client.get("/challenge/alice")
        self.assertEqual(challenge.status_code, 200)

        nonce = challenge.get_json()["nonce"]
        payload = self.make_response(nonce)

        response = self.client.post("/verify", json=payload)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.get_json()["authenticated"]
        )

    def test_replay_is_rejected(self):
        challenge = self.client.get("/challenge/alice")
        nonce = challenge.get_json()["nonce"]

        payload = self.make_response(nonce)

        first = self.client.post("/verify", json=payload)
        second = self.client.post("/verify", json=payload)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 401)
        self.assertFalse(
            second.get_json()["authenticated"]
        )


if __name__ == "__main__":
    unittest.main()
