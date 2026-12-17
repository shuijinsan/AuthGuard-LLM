import io
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "practice_rebuild"
EVIDENCE = ROOT / "evidence"
CANDIDATE = (
    SRC / "results" / "repairs"
    / "auth_v1_fixed_invariant_20261125_033000_593068.py"
)
TTL_SCRIPT = SRC / "verify_candidate_ttl.py"
sys.path.insert(0, str(SRC))


def check_original_suite():
    suite = unittest.defaultTestLoader.discover(str(SRC), pattern="test_*.py")
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    failed = len(result.failures) + len(result.errors)
    skipped = len(result.skipped)
    passed = result.testsRun - failed - skipped - len(result.unexpectedSuccesses)
    ok = result.wasSuccessful() and passed == result.testsRun == 29
    return passed, result.testsRun, ok


def check_candidate():
    if not TTL_SCRIPT.is_file() or not CANDIDATE.is_file():
        print("缺少验证脚本或候选文件，请核对上方路径。")
        return 0, 5, False

    run = subprocess.run(
        [sys.executable, "-B", str(TTL_SCRIPT), str(CANDIDATE)],
        capture_output=True, text=True, cwd=ROOT,
    )
    print(run.stdout, end="")
    if run.stderr:
        print(run.stderr, end="")

    match = re.search(r"TTL boundary checks: (\d+)/(\d+) passed", run.stdout)
    if not match:
        return 0, 5, False
    passed, total = map(int, match.groups())
    return passed, total, run.returncode == 0 and passed == total == 5


def check_web_inputs():
    import web_app

    cases = [
        ("未选择文件", None, None, 400, "请选择要上传的 Python 源码文件。"),
        ("扩展名错误", "notes.txt", b"hello", 400, "当前支持 .py 文件"),
        ("空源码文件", "empty.py", b"", 400, "文件内容为空"),
        ("编码错误", "bad.py", b"\xff", 400, "文件编码无法识别"),
        ("Python 语法错误", "syntax.py", b"def f(:", 400, "源码第 1 行存在语法错误"),
        ("上传请求过大", "large.py", b" " * (1024 * 1024 + 1), 413, "上传请求超过"),
        ("正常源码上传", "example.py", b"def example():\n    return 1\n", 200, "文件已读取"),
    ]
    client = web_app.app.test_client()
    passed = 0

    with patch.object(web_app, "detect_code") as detector:
        for label, filename, data, expected, message in cases:
            detector.reset_mock()
            form = {
                "mode": "invariant",
                "profile": "challenge_response",
                "action": "upload" if expected == 200 else "detect",
            }
            if filename is not None:
                form["source"] = (io.BytesIO(data), filename)

            response = client.post("/", data=form, content_type="multipart/form-data")
            page = response.get_data(as_text=True)
            ok = (
                response.status_code == expected
                and message in page
                and detector.call_count == 0
            )
            passed += int(ok)
            print(f"{'PASS' if ok else 'FAIL'}  {label}  "
                  f"HTTP={response.status_code}  模型调用={detector.call_count}")

    return passed, len(cases), passed == len(cases)


def main():
    groups = [
        ("原有本地功能测试", check_original_suite),
        ("候选补丁时间边界", check_candidate),
        ("Web 上传输入校验", check_web_inputs),
    ]
    results = []
    for name, check in groups:
        print(f"\n=== {name} ===", flush=True)
        results.append((name, *check()))

    print("\n=== AuthGuard-LLM 功能测试汇总 ===")
    print(f"候选文件：{CANDIDATE.name}")
    for name, passed, total, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}：{passed}/{total}")

    total_passed = sum(row[1] for row in results)
    total_run = sum(row[2] for row in results)
    all_ok = all(row[3] for row in results)
    print(f"总计：{total_passed}/{total_run}　结果：{'全部通过' if all_ok else '需检查'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
