import secrets
import time
import hmac
import hashlib

from flask import Flask, jsonify, request


app = Flask(__name__)




USER_KEYS = {
    "alice": b"authguard-demo-key-alice",
    "bob": b"authguard-demo-key-bob"
}


challenges = {}


def make_mac(key, username, nonce):
    message = f"login:{username}:{nonce}".encode("utf-8")

    mac = hmac.new(
        key,
        message,
        hashlib.sha256
    )

    return mac.hexdigest()


@app.get("/challenge/<username>")
def issue_challenge(username):
    if username not in USER_KEYS:
        return jsonify({"error": "unknown user"}), 404

    nonce = secrets.token_urlsafe(24)

    challenges[nonce] = {
        "username": username,
        "issued_at": time.time(),
        "used": False
    }

    return jsonify({
        "username": username,
        "nonce": nonce
    }), 200


@app.post("/verify")
def verify():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "invalid JSON"}), 400

    username = data.get("username")
    nonce = data.get("nonce")
    supplied_mac = data.get("mac")

    if not all(isinstance(x, str) for x in
               [username, nonce, supplied_mac]):
        return jsonify({"error": "invalid fields"}), 400

    if username not in USER_KEYS:
        return jsonify({"authenticated": False}), 401

    record = challenges.get(nonce)

    if record is None:
        return jsonify({"authenticated": False}), 401



    if record["username"] != username:
        return jsonify({
            "authenticated": False,
            "error": "identity mismatch"
        }), 401

    
    if record["used"]:
        return jsonify({
            "authenticated": False,
            "error": "challenge already used"
        }), 401


     
    expected_mac = make_mac(
    USER_KEYS[username],
    username,
    nonce
)

    
      
    if not hmac.compare_digest(expected_mac, supplied_mac):
        return jsonify({
            "authenticated": False,
            "error": "invalid authentication code"
        }), 401

    return jsonify({
    "authenticated": True,
    "user": username
}), 200

    record["used"] = True

    return jsonify({"authenticated": True}), 200

    
    record["used"] = True

    return jsonify({"authenticated": True}), 200



if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
