import unittest
import hmac
import hashlib

from binding_lab import app, challenges, USER_KEYS


class BindingTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        challenges.clear()

    def make_auth(self, username):
        response = self.client.get(
            f"/challenge/{username}"
        )

        self.assertEqual(response.status_code, 200)

        nonce = response.get_json()["nonce"]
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

    def test_alice_authentication(self):
        payload = self.make_auth("alice")

        response = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["authenticated"])
        self.assertEqual(response.get_json()["user"], "alice")

    def test_bob_authentication(self):
        payload = self.make_auth("bob")

        response = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["user"], "bob")

    def test_cross_user_identity_rejected(self):
        payload = self.make_auth("alice")

        # 保留 Alice 的 nonce 和 MAC，
        # 仅把请求身份替换为 Bob
        payload["username"] = "bob"

        response = self.client.post(
            "/verify",
            json=payload
        )

        self.assertEqual(response.status_code, 401)
        self.assertFalse(
            response.get_json()["authenticated"]
        )


if __name__ == "__main__":
    unittest.main()
