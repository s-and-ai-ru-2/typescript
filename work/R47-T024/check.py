#!/usr/bin/env python3
"""Verification script for R47-T024 (exercises/practice/saddle-points readability refactor)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
from typing import Any


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "saddle-points"
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent

NAMED_CASES = [
    {
        "name": "Can identify single saddle point",
        "uuid": "3e374e63-a2e0-4530-a39a-d53c560382bd",
        "input": [[9, 8, 7], [5, 3, 2], [6, 6, 7]],
        "expected": [{"row": 2, "column": 1}],
    },
    {
        "name": "Can identify that empty matrix has no saddle points",
        "uuid": "6b501e2b-6c1f-491f-b1bb-7f278f760534",
        "input": [[]],
        "expected": [],
    },
    {
        "name": "Can identify lack of saddle points when there are none",
        "uuid": "8c27cc64-e573-4fcb-a099-f0ae863fb02f",
        "input": [[1, 2, 3], [3, 1, 2], [2, 3, 1]],
        "expected": [],
    },
]


def run_cmd(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and return the completed process."""
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def parse_jest_output(output: str) -> tuple[int, int, int, list[str]]:
    """Extract total, passed, failed counts and passed test names from Jest output."""
    passed_names = re.findall(r"✓\s+(.+?)(?:\s+\(\d+\s+m?s\))?$", output, flags=re.MULTILINE)
    summary_match = re.search(
        r"Tests:\s+(?:(\d+)\s+failed,\s+)?(?:(\d+)\s+skipped,\s+)?(?:(\d+)\s+passed,\s+)?(\d+)\s+total",
        output,
    )
    if not summary_match:
        return 0, 0, 0, passed_names
    failed = int(summary_match.group(1) or 0)
    passed = int(summary_match.group(3) or 0)
    total = int(summary_match.group(4) or 0)
    return total, passed, failed, passed_names


def get_tool_versions(exercise_copy: pathlib.Path, env: dict[str, str]) -> dict[str, str]:
    """Collect versions of Python, Node, npm, Corepack, Yarn, Jest, and TypeScript."""
    versions: dict[str, str] = {"python": sys.version.split()[0]}
    commands = {
        "node": ["node", "--version"],
        "npm": ["npm", "--version"],
        "corepack": ["corepack", "--version"],
        "yarn": ["corepack", "yarn", "--version"],
        "jest": ["corepack", "yarn", "jest", "--version"],
        "typescript": ["corepack", "yarn", "tsc", "--version"],
    }
    for name, cmd in commands.items():
        proc = run_cmd(cmd, cwd=exercise_copy, env=env)
        versions[name] = proc.stdout.strip() if proc.returncode == 0 else f"error (rc={proc.returncode})"
    return versions


def run_in_temp_copy(
    exercise_dir: pathlib.Path,
    solution_rel: str,
    test_rel: str,
    solution_code: str,
    env: dict[str, str],
    *,
    force_zero_tests: bool = False,
) -> tuple[int, int, str, list[str]]:
    """Copy exercise to a temp dir, substitute solution code, enable all cases, and run package.json test."""
    with tempfile.TemporaryDirectory(prefix="saddle-points-check-") as tmp_dir:
        temp_ex = pathlib.Path(tmp_dir) / "saddle-points"
        shutil.copytree(exercise_dir, temp_ex)
        (temp_ex / solution_rel).write_text(solution_code, encoding="utf-8")

        test_file = temp_ex / test_rel
        test_src = test_file.read_text(encoding="utf-8")
        if force_zero_tests:
            test_src = "import { describe } from '@jest/globals'\ndescribe('Saddle Points', () => {})\n"
        else:
            test_src = re.sub(r"\bxit\(", "it(", test_src)
        test_file.write_text(test_src, encoding="utf-8")

        install_proc = run_cmd(["corepack", "yarn", "install", "--no-immutable"], cwd=temp_ex, env=env)
        if install_proc.returncode != 0:
            raise RuntimeError(f"yarn install failed (rc={install_proc.returncode}): {install_proc.stderr}")

        pkg = json.loads((temp_ex / "package.json").read_text(encoding="utf-8"))
        test_cmd = shlex.split(pkg["scripts"]["test"])
        test_proc = run_cmd(test_cmd, cwd=temp_ex, env=env)
        combined = test_proc.stdout + ("\n" + test_proc.stderr if test_proc.stderr else "")
        return install_proc.returncode, test_proc.returncode, combined, test_cmd


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify saddle-points reference before/after refactor.")
    parser.add_argument("--simulate-zero-tests", action="store_true", help="Simulate a zero-test run failure.")
    parser.add_argument("--simulate-nonzero-exit", action="store_true", help="Simulate a non-zero child exit failure.")
    parser.add_argument("--simulate-assertion-failure", action="store_true", help="Simulate an assertion failure.")
    parser.add_argument("--simulate-broken-ref", action="store_true", help="Break the reference in temp copy only.")
    args = parser.parse_args()
    is_simulation = (
        args.simulate_zero_tests
        or args.simulate_nonzero_exit
        or args.simulate_assertion_failure
        or args.simulate_broken_ref
    )

    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    # 1. Verify learner stub is unsolved
    stub_code = (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8")
    if "Remove this line and implement the function" not in stub_code:
        raise AssertionError(f"Learner stub {solution_rel} appears modified or solved.")

    # 2. Verify tests.toml parses
    with (EXERCISE_DIR / ".meta" / "tests.toml").open("rb") as f:
        toml_data = tomllib.load(f)

    env = os.environ.copy()
    env["CI"] = "true"
    env.pop("NODE_OPTIONS", None)

    # 3. Get 'before' (origin/main) and 'after' (working tree) reference code
    before_proc = run_cmd(
        ["git", "show", f"origin/main:exercises/practice/saddle-points/{example_rel}"],
        cwd=REPO_ROOT,
    )
    if before_proc.returncode != 0:
        raise RuntimeError(f"Could not read before reference from origin/main: {before_proc.stderr}")
    before_code = before_proc.stdout
    after_code = (EXERCISE_DIR / example_rel).read_text(encoding="utf-8")

    if args.simulate_nonzero_exit:
        after_code = "export function saddlePoints() { return 123 }\n"
    elif args.simulate_broken_ref:
        after_code = after_code.replace("return points", "return []")

    # 4. Run 'after' reference in temp copy
    install_rc, after_rc, after_out, test_cmd = run_in_temp_copy(
        EXERCISE_DIR,
        solution_rel,
        test_rel,
        after_code,
        env,
        force_zero_tests=args.simulate_zero_tests,
    )
    if after_rc != 0:
        print(after_out)
        print(f"FAIL: child test process exited with non-zero code {after_rc}", file=sys.stderr)
        return 1

    after_total, after_passed, after_failed, after_passed_names = parse_jest_output(after_out)
    print(f"After-refactor executed test cases: {after_total} (passed={after_passed}, failed={after_failed})")

    if after_total == 0:
        print("FAIL: zero-test run detected (0 cases executed)", file=sys.stderr)
        return 1
    if after_failed != 0 or after_passed != after_total:
        print("FAIL: not all executed test cases passed", file=sys.stderr)
        return 1

    if args.simulate_assertion_failure:
        raise AssertionError("Simulated assertion failure: named case check failed")

    for case in NAMED_CASES:
        if case["name"] not in after_passed_names:
            raise AssertionError(f"Named case did not pass: {case['name']}")

    if not is_simulation:
        # 5. Run 'before' reference in temp copy and confirm agreement
        _, before_rc, before_out, _ = run_in_temp_copy(EXERCISE_DIR, solution_rel, test_rel, before_code, env)
        if before_rc != 0:
            raise AssertionError(f"Before-refactor reference failed with exit code {before_rc}")
        before_total, before_passed, before_failed, before_passed_names = parse_jest_output(before_out)
        print(f"Before-refactor executed test cases: {before_total} (passed={before_passed}, failed={before_failed})")
        if before_passed_names != after_passed_names:
            raise AssertionError("Before and after passing test lists do not match!")

        # 6. Confirm learner stub still fails in temp copy
        _, stub_rc, _, _ = run_in_temp_copy(EXERCISE_DIR, solution_rel, test_rel, stub_code, env)
        if stub_rc == 0:
            raise AssertionError("Learner stub unexpectedly passed tests!")

        with tempfile.TemporaryDirectory(prefix="saddle-points-ver-") as vdir:
            vex = pathlib.Path(vdir) / "saddle-points"
            shutil.copytree(EXERCISE_DIR, vex)
            run_cmd(["corepack", "yarn", "install", "--no-immutable"], cwd=vex, env=env)
            tool_versions = get_tool_versions(vex, env)

        results_payload: dict[str, Any] = {
            "task": "R47-T024",
            "exercise": "exercises/practice/saddle-points",
            "config_paths": {
                "solution": solution_rel,
                "test": test_rel,
                "example": example_rel,
            },
            "learner_stub_unsolved": True,
            "learner_stub_test_exit_code": stub_rc,
            "toml_parsed": True,
            "toml_case_count": len(toml_data),
            "before_run": {
                "test_exit_code": before_rc,
                "executed_cases": before_total,
                "passed_cases": before_passed,
                "failed_cases": before_failed,
                "passed_cases_list": before_passed_names,
            },
            "after_run": {
                "command": test_cmd,
                "install_exit_code": install_rc,
                "test_exit_code": after_rc,
                "executed_cases": after_total,
                "passed_cases": after_passed,
                "failed_cases": after_failed,
                "passed_cases_list": after_passed_names,
            },
            "before_and_after_agree": before_passed_names == after_passed_names,
            "named_cases": [
                {
                    "name": case["name"],
                    "uuid": case["uuid"],
                    "input": case["input"],
                    "expected": case["expected"],
                    "actual_passed_before": case["name"] in before_passed_names,
                    "actual_passed_after": case["name"] in after_passed_names,
                }
                for case in NAMED_CASES
            ],
            "tool_versions": tool_versions,
        }
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        (EVIDENCE_DIR / "results.json").write_text(json.dumps(results_payload, indent=2) + "\n", encoding="utf-8")
        (EVIDENCE_DIR / "test-output.log").write_text(
            "=== BEFORE REFACTOR ===\n" + before_out + "\n=== AFTER REFACTOR ===\n" + after_out,
            encoding="utf-8",
        )

    print("PASS: All checks succeeded.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL (assertion): {exc}", file=sys.stderr)
        sys.exit(1)
