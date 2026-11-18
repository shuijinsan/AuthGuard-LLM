"""A local-only HMAC challenge-response reference for INV-01/02/03.
Demo keys and in-process state are intentionally non-production.
"""
import hashlib
import hmac
import secrets
import threading
import time
from flask import Flask, jsonify, request

app = Flask(__name__)
USER_KEYS = {
    "alice": b"authguard-demo-key-alice",
    "bob": b"authguard-demo-key-bob",
}
CHALLENGE_TTL_SECONDS = 120
challenges = {}
_state_lock = threading.Lock()


def make_mac(key, username, nonce):
    message = f"login:{username}:{nonce}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


@app.get("/challenge/<username>")
def issue_challenge(username):
    if username not in USER_KEYS:
        return jsonify({"error": "unknown user"}), 404
    nonce = secrets.token_urlsafe(24)
    with _state_lock:
        challenges[nonce] = {
            "username": username,
            "issued_at": time.time(),
            "used": False,
        }
    return jsonify({"username": username, "nonce": nonce}), 200


@app.post("/verify")
def verify():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid JSON"}), 400
    username = data.get("username")
    nonce = data.get("nonce")
    supplied_mac = data.get("mac")
    if not all(isinstance(v, str) for v in (username, nonce, supplied_mac)):
        return jsonify({"error": "invalid fields"}), 400
    if username not in USER_KEYS:
        return jsonify({"authenticated": False}), 401

    # Hold the lock through check + successful consumption to prevent two
    # concurrent verification requests from accepting the same challenge.
    with _state_lock:
        record = challenges.get(nonce)
        if record is None or record["username"] != username or record["used"]:
            return jsonify({"authenticated": False}), 401
        age = time.time() - record["issued_at"]
        if age < 0 or age > CHALLENGE_TTL_SECONDS:
            return jsonify({"authenticated": False}), 401
        expected_mac = make_mac(USER_KEYS[username], username, nonce)
        if not hmac.compare_digest(expected_mac, supplied_mac):
            return jsonify({"authenticated": False}), 401
        record["used"] = True
    return jsonify({"authenticated": True, "user": username}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
