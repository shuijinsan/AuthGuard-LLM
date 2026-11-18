import json
import hmac
import hashlib
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:5000"
KEY = b"authguard-demo-key-alice"

# 1. 请求服务器签发挑战
with urllib.request.urlopen(
    BASE_URL + "/challenge/alice"
) as response:
    challenge = json.load(response)

nonce = challenge["nonce"]

# 2. 客户端计算 HMAC
message = f"login:alice:{nonce}".encode("utf-8")
mac = hmac.new(
    KEY,
    message,
    hashlib.sha256
).hexdigest()

# 3. 提交认证请求
payload = json.dumps({
    "username": "alice",
    "nonce": nonce,
    "mac": mac
}).encode("utf-8")


def send_auth_request(payload):
    req = urllib.request.Request(
        BASE_URL + "/verify",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.load(response)

    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


# 第一次提交：正常认证
status1, result1 = send_auth_request(payload)

print("First authentication:")
print("HTTP status:", status1)
print("Result:", result1)

# 第二次提交：重放完全相同的认证数据
status2, result2 = send_auth_request(payload)

print("\nReplay authentication:")
print("HTTP status:", status2)
print("Result:", result2)
