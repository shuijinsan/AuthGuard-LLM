
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from datetime import datetime
from pathlib import Path


# =========================
# 1. 项目路径与测试配置
# =========================

BASE_DIR = Path(__file__).resolve().parent

REPAIR_DIR = BASE_DIR / "results" / "repairs"
RESULT_DIR = BASE_DIR / "results"

CASE_CONFIG = {
    "auth_v0_vulnerable": {
        "module": "app",
        "test_file": "test_replay.py",
        "expected_tests": 3
    },
    "integrity_v0_vulnerable": {
        "module": "integrity_lab",
        "test_file": "test_integrity.py",
        "expected_tests": 4
    },
    "binding_v0_vulnerable": {
        "module": "binding_lab",
        "test_file": "test_binding.py",
        "expected_tests": 3
    }
}


# =========================
# 2. 单份修复代码验证
# =========================

def validate_candidate(candidate_path, config):

    start = time.perf_counter()

    # 在独立临时目录中准备测试文件
    with tempfile.TemporaryDirectory() as temp:

        temp_dir = Path(temp)

        # 将候选修复代码复制成测试所需的模块名
        shutil.copy2(
            candidate_path,
            temp_dir / f"{config['module']}.py"
        )

        # 复制对应的测试脚本
        shutil.copy2(
            BASE_DIR / config["test_file"],
            temp_dir / config["test_file"]
        )

        # 不向测试进程传递 DeepSeek API Key
        env = os.environ.copy()
        env.pop("DEEPSEEK_API_KEY", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.pop("PYTHONPATH", None)

        # 构造 unittest 命令
        command = [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            ".",
            "-p",
            config["test_file"],
            "-v"
        ]

        try:

            process = subprocess.run(
                command,
                cwd=temp_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )

            output = process.stdout + process.stderr
            return_code = process.returncode
            timed_out = False

        except subprocess.TimeoutExpired:

            output = "Validation timed out after 30 seconds"
            return_code = -1
            timed_out = True

    elapsed = time.perf_counter() - start

    # =========================
    # 3. 解析 unittest 结果
    # =========================

    match = re.search(
        r"Ran (\d+) tests?",
        output
    )

    tests_run = int(match.group(1)) if match else 0

    # 统计跳过的测试
    skipped_match = re.search(r"skipped=(\d+)", output)

    skipped_count = (
        int(skipped_match.group(1))
        if skipped_match
        else 0
    )

    # 所有要求的测试必须执行并通过
    success = (
        return_code == 0
        and tests_run == config["expected_tests"]
        and skipped_count == 0
        and not timed_out
    )

    return {
        "candidate": candidate_path.name,
        "tests_run": tests_run,
        "expected_tests": config["expected_tests"],
        "skipped_tests": skipped_count,
        "success": success,
        "return_code": return_code,
        "timed_out": timed_out,
        "elapsed_seconds": round(elapsed, 4),
        "test_output": output
    }


# =========================
# 4. 命令行入口
# =========================

def main():

    parser = argparse.ArgumentParser(
        description="AuthGuard-LLM Repair Validator"
    )

    parser.add_argument(
        "--case",
        required=True,
        choices=list(CASE_CONFIG.keys()),
        help="Vulnerability case to validate"
    )

    parser.add_argument(
        "--mode",
        choices=["baseline", "invariant", "both"],
        default="both",
        help="Repair mode"
    )

    args = parser.parse_args()

    config = CASE_CONFIG[args.case]

    # 检查测试文件是否存在
    test_path = BASE_DIR / config["test_file"]

    if not test_path.is_file():
        parser.error(
            f"Test file not found: {test_path}"
        )

    # 选择检测模式
    if args.mode == "both":
        modes = ["baseline", "invariant"]
    else:
        modes = [args.mode]

    results = []

    # =========================
    # 5. 逐种模式验证
    # =========================

    for mode in modes:

        pattern = f"{args.case}_{mode}_*.py"

        candidates = sorted(
            REPAIR_DIR.glob(pattern),
            key=lambda p: p.stat().st_mtime
        )

        if not candidates:
            print(f"No repair candidate for: {args.case} / {mode}")
            continue

        # 使用最新生成的候选修复代码
        candidate = candidates[-1]

        print()
        print("=" * 60)
        print(f"Case: {args.case}")
        print(f"Mode: {mode}")
        print(f"Validating: {candidate.name}")
        print("=" * 60)

        result = validate_candidate(
            candidate,
            config
        )

        result["case_id"] = args.case
        result["mode"] = mode

        results.append(result)

        print(result["test_output"])

        print(
            f"Repair successful: {result['success']}"
        )

    # =========================
    # 6. 保存验证报告
    # =========================

    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    report_path = (
        RESULT_DIR
        / f"repair_validation_{args.case}_{run_id}.json"
    )

    report_path.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print()
    print("=" * 60)
    print("Validation Summary")

    for result in results:
        print(
            f"{result['mode']}: "
            f"success={result['success']}, "
            f"tests={result['tests_run']}/"
            f"{result['expected_tests']}"
        )

    print("Validation report:", report_path)


if __name__ == "__main__":
    main()

