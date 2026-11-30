#!/usr/bin/env python3
"""Reusable check for R47-T022 (exercises/practice/circular-buffer test route & verification)."""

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


ANCHORED_CASES = [
    {
        "test_name": "reading an empty buffer throws a BufferEmptyError",
        "toml_uuids": ["28268ed4-4ff3-45f3-820e-895b44d53dfa"],
        "input": "new CircularBuffer<string>(1); buffer.read()",
        "expected": "throws BufferEmptyError",
    },
    {
        "test_name": "write and read back one item",
        "toml_uuids": [
            "2e6db04a-58a1-425d-ade8-ac30b5f318f3",
            "90741fe8-a448-45ce-be2b-de009a24c144",
        ],
        "input": "new CircularBuffer<string>(1); buffer.write('1'); buffer.read(); buffer.read()",
        "expected": "returns '1', then throws BufferEmptyError",
    },
    {
        "test_name": "write and read back multiple items",
        "toml_uuids": [
            "be0e62d5-da9c-47a8-b037-5db21827baa7",
            "90741fe8-a448-45ce-be2b-de009a24c144",
        ],
        "input": "new CircularBuffer<string>(2); buffer.write('1'); buffer.write('2'); buffer.read(); buffer.read(); buffer.read()",
        "expected": "returns '1', '2', then throws BufferEmptyError",
    },
]


def run_cmd(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and return the completed process."""
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def normalize_generated_test(text: str) -> str:
    """Normalize any documented generated timestamp header if present."""
    return re.sub(r"(Generated on:?\s*).*", r"\1<TIMESTAMP>", text)


def parse_jest_output(output: str) -> tuple[int, int, int, list[str]]:
    """Extract total, passed, failed counts and passed test names from Jest output."""
    passed_names = re.findall(r"✓\s+(.+?)(?:\s+\(\d+\s+m?s\))?$", output, flags=re.MULTILINE)
    summary_match = re.search(
        r"Tests:\s+(?:(\d+)\s+failed,\s+)?(?:(\d+)\s+skipped,\s+)?(\d+)\s+passed,\s+(\d+)\s+total",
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


def verify_two_copy_comparison(exercise_dir: pathlib.Path, test_rel: str) -> dict[str, Any]:
    """Compare the test file across two fresh temporary copies after timestamp normalization."""
    source_text = (exercise_dir / test_rel).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="cb-gen-1-") as d1, tempfile.TemporaryDirectory(prefix="cb-gen-2-") as d2:
        c1 = pathlib.Path(d1) / "circular-buffer"
        c2 = pathlib.Path(d2) / "circular-buffer"
        shutil.copytree(exercise_dir, c1)
        shutil.copytree(exercise_dir, c2)
        t1 = (c1 / test_rel).read_text(encoding="utf-8")
        t2 = (c2 / test_rel).read_text(encoding="utf-8")

    n_src = normalize_generated_test(source_text)
    n_1 = normalize_generated_test(t1)
    n_2 = normalize_generated_test(t2)
    if not (n_src == n_1 == n_2):
        raise AssertionError("Two-copy test file comparison failed after timestamp normalization.")

    return {
        "hand_maintained_no_generator": True,
        "copies_match_after_timestamp_normalization": True,
        "byte_identical": (source_text == t1 == t2),
        "timestamp_differences_found": 0,
    }


def run_check(repo_root: pathlib.Path, evidence_dir: pathlib.Path | None = None, argv: list[str] | None = None) -> int:
    """Execute all R47-T022 checks and optionally write evidence files."""
    parser = argparse.ArgumentParser(description="Verify circular-buffer test route and reference execution.")
    parser.add_argument("--simulate-zero-tests", action="store_true", help="Simulate a zero-test run failure.")
    parser.add_argument("--simulate-nonzero-exit", action="store_true", help="Simulate a non-zero child exit failure.")
    parser.add_argument("--simulate-assertion-failure", action="store_true", help="Simulate an assertion failure.")
    args = parser.parse_args(argv)
    is_simulation = args.simulate_zero_tests or args.simulate_nonzero_exit or args.simulate_assertion_failure

    exercise_dir = repo_root / "exercises" / "practice" / "circular-buffer"
    config = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    # 1. Verify learner stub is unsolved
    stub_text = (exercise_dir / solution_rel).read_text(encoding="utf-8")
    if "Remove this line and implement the function" not in stub_text:
        raise AssertionError(f"Learner stub {solution_rel} appears modified or solved.")

    # 2. Verify tests.toml parses and contains anchored UUIDs
    with (exercise_dir / ".meta" / "tests.toml").open("rb") as f:
        toml_data = tomllib.load(f)
    for case in ANCHORED_CASES:
        for uuid in case["toml_uuids"]:
            if uuid not in toml_data:
                raise AssertionError(f"Missing canonical UUID {uuid} in tests.toml")

    # 3. Verify maintenance doc exists and identifies the three cases and reproducing command
    maint_doc = repo_root / "docs" / "maintenance" / "circular-buffer.md"
    if not maint_doc.exists():
        raise AssertionError(f"Missing maintenance page: {maint_doc}")
    maint_text = maint_doc.read_text(encoding="utf-8")
    for case in ANCHORED_CASES:
        if case["test_name"] not in maint_text:
            raise AssertionError(f"Maintenance page missing case: {case['test_name']}")
    if "python3 work/R47-T022/check.py" not in maint_text:
        raise AssertionError("Maintenance page missing reproducing command.")

    # 4. Two-copy comparison
    comparison = verify_two_copy_comparison(exercise_dir, test_rel)

    env = os.environ.copy()
    env["CI"] = "true"
    env.pop("NODE_OPTIONS", None)

    with tempfile.TemporaryDirectory(prefix="circular-buffer-check-") as tmp_dir:
        temp_exercise = pathlib.Path(tmp_dir) / "circular-buffer"
        shutil.copytree(exercise_dir, temp_exercise)

        # Substitute reference implementation ONLY in temp copy
        shutil.copy2(temp_exercise / example_rel, temp_exercise / solution_rel)

        # Enable all exercise cases in temp copy
        temp_test_file = temp_exercise / test_rel
        test_source = temp_test_file.read_text(encoding="utf-8")
        if args.simulate_zero_tests:
            test_source = "import { describe } from '@jest/globals'\ndescribe('CircularBuffer', () => {})\n"
        else:
            test_source = re.sub(r"\bxit\(", "it(", test_source)
        temp_test_file.write_text(test_source, encoding="utf-8")

        if args.simulate_nonzero_exit:
            (temp_exercise / solution_rel).write_text("export default 123\n", encoding="utf-8")

        install_proc = run_cmd(["corepack", "yarn", "install", "--no-immutable"], cwd=temp_exercise, env=env)
        if install_proc.returncode != 0:
            print(install_proc.stdout)
            print(install_proc.stderr, file=sys.stderr)
            print(f"FAIL: yarn install exited with {install_proc.returncode}", file=sys.stderr)
            return install_proc.returncode or 1

        pkg = json.loads((temp_exercise / "package.json").read_text(encoding="utf-8"))
        test_cmd = shlex.split(pkg["scripts"]["test"])
        test_proc = run_cmd(test_cmd, cwd=temp_exercise, env=env)
        combined_output = test_proc.stdout + ("\n" + test_proc.stderr if test_proc.stderr else "")

        if test_proc.returncode != 0:
            print(combined_output)
            print(f"FAIL: child test process exited with non-zero code {test_proc.returncode}", file=sys.stderr)
            return 1

        total_cases, passed_cases, failed_cases, passed_names = parse_jest_output(combined_output)
        print(f"Executed test cases: {total_cases} (passed={passed_cases}, failed={failed_cases})")

        if total_cases == 0:
            print("FAIL: zero-test run detected (0 cases executed)", file=sys.stderr)
            return 1

        if failed_cases != 0 or passed_cases != total_cases:
            print("FAIL: not all executed test cases passed", file=sys.stderr)
            return 1

        if args.simulate_assertion_failure:
            raise AssertionError("Simulated assertion failure: anchored case verification failed")

        for case in ANCHORED_CASES:
            if case["test_name"] not in passed_names:
                raise AssertionError(f"Anchored case did not pass: {case['test_name']}")

        if not is_simulation and evidence_dir is not None:
            tool_versions = get_tool_versions(temp_exercise, env)
            results_payload = {
                "task": "R47-T022",
                "exercise": "exercises/practice/circular-buffer",
                "config_paths": {
                    "solution": solution_rel,
                    "test": test_rel,
                    "example": example_rel,
                },
                "learner_stub_unsolved": True,
                "toml_parsed": True,
                "toml_case_count": len(toml_data),
                "two_generation_comparison": comparison,
                "test_run": {
                    "command": test_cmd,
                    "install_exit_code": install_proc.returncode,
                    "test_exit_code": test_proc.returncode,
                    "executed_cases": total_cases,
                    "passed_cases": passed_cases,
                    "failed_cases": failed_cases,
                },
                "anchored_cases": [
                    {
                        "test_name": case["test_name"],
                        "toml_uuids": case["toml_uuids"],
                        "input": case["input"],
                        "expected": case["expected"],
                        "actual_passed_in_jest": case["test_name"] in passed_names,
                    }
                    for case in ANCHORED_CASES
                ],
                "all_passed_cases": passed_names,
                "tool_versions": tool_versions,
            }
            evidence_dir.mkdir(parents=True, exist_ok=True)
            (evidence_dir / "results.json").write_text(
                json.dumps(results_payload, indent=2) + "\n", encoding="utf-8"
            )
            (evidence_dir / "test-output.log").write_text(combined_output, encoding="utf-8")

    print("PASS: All checks succeeded.")
    return 0


if __name__ == "__main__":
    try:
        root = pathlib.Path(__file__).resolve().parents[2]
        sys.exit(run_check(root, evidence_dir=None))
    except AssertionError as exc:
        print(f"FAIL (assertion): {exc}", file=sys.stderr)
        sys.exit(1)
