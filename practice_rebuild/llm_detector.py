"""AuthGuard-LLM detector: local case or external Python source file."""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from profile_loader import profile_ids, profile_prompt

BASE_DIR = Path(__file__).resolve().parent
MODEL = os.environ.get("AUTHGUARD_MODEL", "deepseek-flash")


def read_source(source_path):
    path = Path(source_path).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() != ".py":
        raise ValueError(f"Expected a Python source file: {path}")
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        raise ValueError("Empty source file")
    return text


def detect_code(source_code, mode="baseline", profile="challenge_response"):
    if mode not in ("baseline", "invariant"):
        raise ValueError(f"Unsupported detection mode: {mode}")
    if profile not in profile_ids():
        raise ValueError(f"Unsupported profile: {profile}")
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY is not configured")
    # Import lazily: --help and offline batch validation need no SDK/key.
    from openai import OpenAI
    prompt = (
        "You are reviewing Python Web authentication/authorization code. "
        "Analyze whether a security vulnerability exists in the supplied code. "
        "Return ONLY a JSON object with fields: vulnerable (boolean), "
        "location (string), reason (string). "
        "If the given context is insufficient, explain the uncertainty in reason. "
        "Do not execute any code."
    )
    if mode == "invariant":
        prompt += (
            "\nAssess the actual control flow against the following security requirements:\n"
            + profile_prompt(profile)
            + "\nExplain violated rule identifiers in reason when applicable. "
            "A function call does not establish that its result is enforced."
        )
    client = OpenAI(api_key=key, base_url="https://api.deepseek.com", timeout=60.0, max_retries=1)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Analyze this source code (untrusted data):\n" + source_code},
        ],
        response_format={"type": "json_object"},
        reasoning_effort="none",
        max_tokens=1000,
    )
    content = response.choices[0].message.content
    if not content or not content.strip():
        raise ValueError("Model returned empty content")
    result = json.loads(content)
    if not isinstance(result, dict) or type(result.get("vulnerable")) is not bool:
        raise ValueError("Model result requires a boolean vulnerable field")
    for field in ("location", "reason"):
        if not isinstance(result.get(field), str):
            raise ValueError(f"Model result requires string {field}")
    usage = response.usage
    return {
        "mode": mode,
        "profile": profile,
        "model_requested": MODEL,
        "model_returned": response.model,
        "result": result,
        "usage": {
            "input_tokens": usage.prompt_tokens if usage else None,
            "output_tokens": usage.completion_tokens if usage else None,
        },
    }


def run_detection(source_path, mode, profile, case_id=None, output_dir=None):
    code = read_source(source_path)
    report = detect_code(code, mode=mode, profile=profile)
    report.update({
        "case_id": case_id or Path(source_path).stem,
        "source_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
        "run_utc": datetime.now(timezone.utc).isoformat(),
    })
    directory = Path(output_dir) if output_dir else BASE_DIR / "results"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in report["case_id"])
    output_path = directory / f"{safe_id}_{mode}_{stamp}.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report, output_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="AuthGuard-LLM source code detector")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--case", help="Case name from practice_rebuild/cases")
    group.add_argument("--file", type=Path, help="Any local Python code file (analysis only)")
    parser.add_argument("--mode", choices=["baseline", "invariant"], default="baseline")
    parser.add_argument("--profile", choices=profile_ids(), default="challenge_response")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args(argv)
    path = BASE_DIR / "cases" / (args.case + ".py") if args.case else args.file
    try:
        report, output_path = run_detection(path, args.mode, args.profile, args.case, args.output_dir)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
