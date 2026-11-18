"""Security profiles for authentication-oriented Python code review."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROFILE_FILE = ROOT / "profiles.json"


def profiles():
    data = json.loads(PROFILE_FILE.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not data:
        raise ValueError("profiles.json must contain a nonempty object")
    return data


def profile_ids():
    return tuple(profiles().keys())


def profile_prompt(profile_id):
    data = profiles()
    if profile_id not in data:
        raise ValueError(f"Unknown security profile: {profile_id}")
    config = data[profile_id]
    checks = config["invariants"]
    return "\n".join(
        f"{key} - {value['name']}: {value['description']}"
        for key, value in checks.items()
    )
