"""Candidate repair generation only; validation is separate."""
import argparse
import ast
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from llm_detector import read_source
from profile_loader import profile_ids, profile_prompt

BASE_DIR = Path(__file__).resolve().parent
MODEL = os.environ.get("AUTHGUARD_MODEL", "deepseek-flash")


def repair_code(source_code, mode, profile="challenge_response", issue=None):
    if mode not in ("baseline", "invariant"):
        raise ValueError(f"Unsupported repair mode: {mode}")
    if profile not in profile_ids():
        raise ValueError(f"Unknown profile: {profile}")
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY is not configured")
    from openai import OpenAI
    prompt = (
        "You are a Python Web application security repair engineer. "
        "Repair the security problem described below with minimal changes. "
        "Preserve the public API and normal behavior. "
        "Return ONLY a JSON object with fixed_code (the complete Python module) "
        "and explanation (string). No Markdown, placeholders or omitted sections."
    )
    if mode == "invariant":
        prompt += "\nRespect these security requirements:\n" + profile_prompt(profile)
    issue = issue or (
        "Inspect the code for authentication/authorization security vulnerabilities "
        "and repair a concrete defect. Explain what you changed."
    )
    client = OpenAI(api_key=key, base_url="https://api.deepseek.com", timeout=120.0, max_retries=1)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Issue:\n" + issue + "\n\nSource code:\n" + source_code},
        ],
        response_format={"type": "json_object"},
        reasoning_effort="none",
        max_tokens=4500,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Empty model response")
    result = json.loads(content)
    code = result.get("fixed_code")
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Missing nonempty fixed_code")
    explanation = result.get("explanation")
    if not isinstance(explanation, str):
        raise ValueError("Missing explanation")
    usage = response.usage
    return {
        "fixed_code": code, "explanation": explanation,
        "model_requested": MODEL, "model_returned": response.model,
        "input_tokens": usage.prompt_tokens if usage else None,
        "output_tokens": usage.completion_tokens if usage else None,
        "finish_reason": response.choices[0].finish_reason,
    }


def save_repair(source_path, mode, profile, case_id=None, issue=None):
    source = read_source(source_path)
    result = repair_code(source, mode, profile, issue=issue)
    target = BASE_DIR / "results" / "repairs"
    target.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    case_name = case_id or Path(source_path).stem
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in case_name)
    prefix = f"{safe_id}_{mode}_{stamp}"
    code_path = target / f"{prefix}.py"
    metadata_path = target / f"{prefix}.json"
    code_path.write_text(result["fixed_code"], encoding="utf-8")
    try:
        ast.parse(result["fixed_code"])
        syntax_ok, syntax_error = True, None
    except SyntaxError as exc:
        syntax_ok, syntax_error = False, f"{exc.msg}, line {exc.lineno}"
    report = {
        "case_id": case_name,
        "profile": profile,
        "mode": mode,
        "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "candidate_file": str(code_path),
        "syntax_ok": syntax_ok,
        "syntax_error": syntax_error,
        "explanation": result["explanation"],
        "model_requested": result["model_requested"],
        "model_returned": result["model_returned"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "finish_reason": result["finish_reason"],
        "validation_status": "NOT_EVALUATED",
    }
    metadata_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report, metadata_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate, do not execute, candidate repairs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--case", help="Local case name")
    group.add_argument("--file", type=Path, help="Local Python source file")
    parser.add_argument("--mode", choices=["baseline", "invariant"], required=True)
    parser.add_argument("--profile", choices=profile_ids(), default="challenge_response")
    parser.add_argument("--issue", help="Verified issue description (same for both modes)")
    args = parser.parse_args(argv)
    source_path = BASE_DIR / "cases" / (args.case + ".py") if args.case else args.file
    try:
        report, path = save_repair(source_path, args.mode, args.profile, args.case, args.issue)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Mode: {args.mode}")
    print(f"Syntax OK: {report['syntax_ok']}")
    print(f"Explanation: {report['explanation']}")
    print(f"Input tokens: {report['input_tokens']}")
    print(f"Output tokens: {report['output_tokens']}")
    print(f"Candidate: {report['candidate_file']}")
    print(f"Report: {path}")
    print("Validation status: NOT_EVALUATED")


if __name__ == "__main__":
    main()
