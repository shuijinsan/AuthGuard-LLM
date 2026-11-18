import argparse
import ast
import json
import os
from datetime import datetime
from pathlib import Path

from openai import OpenAI


ROOT = Path(__file__).resolve().parent
REPAIRS = ROOT / "results" / "repairs"
CASES = ROOT / "cases"

parser = argparse.ArgumentParser()
parser.add_argument("--case", required=True)
parser.add_argument(
    "--mode",
    choices=["baseline", "invariant"],
    required=True
)
args = parser.parse_args()

pattern = f"{args.case}_{args.mode}_*.py"
files = sorted(
    (
        p for p in REPAIRS.glob(pattern)
        if "_retry_" not in p.name
    ),
    key=lambda p: p.stat().st_mtime
)

if not files:
    raise SystemExit("Original candidate not found")

original_candidate = files[-1]
candidate_code = original_candidate.read_text(
    encoding="utf-8-sig"
)

try:
    ast.parse(candidate_code)
    raise SystemExit("Original candidate already passes syntax")
except SyntaxError as error:
    error_message = (
        f"{error.msg}, line {error.lineno}: "
        f"{error.text or ''}"
    )

source_path = CASES / f"{args.case}.py"
source_code = source_path.read_text(encoding="utf-8-sig")

api_key = os.environ.get("DEEPSEEK_API_KEY")
if not api_key:
    raise SystemExit("DEEPSEEK_API_KEY not configured")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com",
    timeout=120,
    max_retries=1
)

prompt = """
You are repairing a Python Flask authentication module.

The previous candidate contains a Python syntax error.
Return the COMPLETE corrected Python module.

Requirements:
- Preserve existing Flask routes and public functions.
- Preserve the intended vulnerability repair.
- Do not use placeholders, ellipses, or omitted sections.
- Correct indentation and Python syntax.
- Return a JSON object with fixed_code and explanation.
"""

user_content = (
    "Original source:\n" + source_code
    + "\n\nPrevious repair candidate:\n" + candidate_code
    + "\n\nSyntax error:\n" + error_message
)

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[
        {"role": "system", "content": prompt},
        {"role": "user", "content": user_content}
    ],
    response_format={"type": "json_object"},
    reasoning_effort="none",
    max_tokens=4500
)

content = response.choices[0].message.content
if not content:
    raise SystemExit("Empty model response")

data = json.loads(content)
fixed_code = data.get("fixed_code")

if not isinstance(fixed_code, str) or not fixed_code.strip():
    raise SystemExit("Model did not return complete code")

try:
    ast.parse(fixed_code)
    syntax_ok = True
    syntax_error = None
except SyntaxError as error:
    syntax_ok = False
    syntax_error = f"{error.msg} at line {error.lineno}"

run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
prefix = f"{args.case}_{args.mode}_retry_{run_id}"

code_path = REPAIRS / f"{prefix}.py"
report_path = REPAIRS / f"{prefix}.json"

code_path.write_text(fixed_code, encoding="utf-8")

report = {
    "case_id": args.case,
    "mode": args.mode,
    "attempt": 2,
    "previous_candidate": original_candidate.name,
    "candidate_file": str(code_path),
    "syntax_ok": syntax_ok,
    "syntax_error": syntax_error,
    "explanation": data.get("explanation"),
    "input_tokens": response.usage.prompt_tokens,
    "output_tokens": response.usage.completion_tokens,
    "finish_reason": response.choices[0].finish_reason
}

report_path.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Case:", args.case)
print("Mode:", args.mode)
print("Syntax retry:", syntax_ok)
print("Syntax error:", syntax_error)
print("Input tokens:", report["input_tokens"])
print("Output tokens:", report["output_tokens"])
print("Saved:", code_path)
