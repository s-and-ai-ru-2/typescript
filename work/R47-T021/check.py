#!/usr/bin/env python3
"""Verification script for R47-T021 (exercises/practice/line-up canonical cases)."""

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
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "line-up"
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent

SELECTED_UUIDS = {
    "7760d1b8-4864-4db4-953b-0fa7c047dbc0": {
        "description": "format smallest non-exceptional ordinal numeral 4",
        "input": {"name": "Gianna", "number": 4},
        "expected": "Gianna, you are the 4th customer we serve today. Thank you!",
    },
    "e8b7c715-6baa-4f7b-8fb3-2fa48044ab7a": {
        "description": "format greatest single digit non-exceptional ordinal numeral 9",
        "input": {"name": "Maarten", "number": 9},
        "expected": "Maarten, you are the 9th customer we serve today. Thank you!",
    },
    "f370aae9-7ae7-4247-90ce-e8ff8c6934df": {
        "description": "format non-exceptional ordinal numeral 5",
        "input": {"name": "Petronila", "number": 5},
        "expected": "Petronila, you are the 5th customer we serve today. Thank you!",
    },
}

BASELINE_COUNTS = {
    "total": 19,
    "included": 19,
    "excluded": 0,
}


def run_cmd(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and return the completed process."""
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def get_tool_versions(exercise_copy: pathlib.Path, env: dict[str, str]) -> dict[str, str]:
    """Collect versions of Python, Node, Corepack, Yarn, Jest, and TypeScript."""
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


def parse_toml_counts(toml_path: pathlib.Path) -> tuple[dict[str, Any], dict[str, int]]:
    """Parse tests.toml and count total, included, and excluded canonical cases."""
    with toml_path.open("rb") as f:
        data = tomllib.load(f)

    total = len(data)
    excluded = sum(1 for entry in data.values() if isinstance(entry, dict) and entry.get("include") is False)
    included = total - excluded
    return data, {"total": total, "included": included, "excluded": excluded}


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


def verify_learner_stub_unsolved(solution_path: pathlib.Path) -> None:
    """Assert that the learner stub in the working tree remains unsolved."""
    content = solution_path.read_text(encoding="utf-8")
    if "Remove this line and implement the function" not in content:
        raise AssertionError(f"Learner stub {solution_path} appears modified or solved.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify line-up canonical cases against reference.")
    parser.add_argument("--simulate-zero-tests", action="store_true", help="Simulate a zero-test run failure.")
    parser.add_argument("--simulate-nonzero-exit", action="store_true", help="Simulate a non-zero child exit failure.")
    parser.add_argument("--simulate-assertion-failure", action="store_true", help="Simulate an assertion failure.")
    args = parser.parse_args()

    is_simulation = args.simulate_zero_tests or args.simulate_nonzero_exit or args.simulate_assertion_failure

    config_path = EXERCISE_DIR / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    # 1. Verify learner stub in working tree is unsolved
    verify_learner_stub_unsolved(EXERCISE_DIR / solution_rel)

    # 2. Parse tests.toml and verify counts and selected UUID comments
    toml_data, after_counts = parse_toml_counts(EXERCISE_DIR / ".meta" / "tests.toml")
    if after_counts != BASELINE_COUNTS:
        raise AssertionError(f"Unexpected inclusion counts: expected {BASELINE_COUNTS}, got {after_counts}")

    for uuid, meta in SELECTED_UUIDS.items():
        if uuid not in toml_data:
            raise AssertionError(f"Missing UUID {uuid} in tests.toml")
        entry = toml_data[uuid]
        if entry.get("description") != meta["description"]:
            raise AssertionError(f"Description mismatch for {uuid}: {entry.get('description')}")
        if not entry.get("comment"):
            raise AssertionError(f"Missing TOML 'comment' rationale for {uuid}")

    env = os.environ.copy()
    env["CI"] = "true"
    env.pop("NODE_OPTIONS", None)

    with tempfile.TemporaryDirectory(prefix="line-up-check-") as tmp_dir:
        temp_exercise = pathlib.Path(tmp_dir) / "line-up"
        shutil.copytree(EXERCISE_DIR, temp_exercise)

        # Substitute reference implementation ONLY in temporary copy
        shutil.copy2(temp_exercise / example_rel, temp_exercise / solution_rel)

        # Enable all exercise cases in temporary copy
        temp_test_file = temp_exercise / test_rel
        test_source = temp_test_file.read_text(encoding="utf-8")
        if args.simulate_zero_tests:
            test_source = re.sub(r"\b(?:x?it)\(", "xit(", test_source)
            # Also replace describe or remove all tests to force 0 total tests
            test_source = "import { describe } from '@jest/globals'\ndescribe('Line Up', () => {})\n"
        else:
            test_source = re.sub(r"\bxit\(", "it(", test_source)
        temp_test_file.write_text(test_source, encoding="utf-8")

        if args.simulate_nonzero_exit:
            (temp_exercise / solution_rel).write_text("export const format = 123\n", encoding="utf-8")

        # Install dependencies in isolated temp copy
        install_proc = run_cmd(["corepack", "yarn", "install", "--immutable"], cwd=temp_exercise, env=env)
        if install_proc.returncode != 0:
            print(install_proc.stdout)
            print(install_proc.stderr, file=sys.stderr)
            print(f"FAIL: yarn install exited with {install_proc.returncode}", file=sys.stderr)
            return install_proc.returncode or 1

        pkg = json.loads((temp_exercise / "package.json").read_text(encoding="utf-8"))
        test_cmd = shlex.split(pkg["scripts"]["test"])

        # Run exercise package.json test script with watch mode disabled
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

        # Verify named cases and all canonical descriptions
        if args.simulate_assertion_failure:
            raise AssertionError("Simulated assertion failure: expected case verification failed")

        for uuid, meta in SELECTED_UUIDS.items():
            if meta["description"] not in passed_names:
                raise AssertionError(f"Named case did not pass: {meta['description']} ({uuid})")

        if not is_simulation:
            tool_versions = get_tool_versions(temp_exercise, env)
            results_payload = {
                "task": "R47-T021",
                "exercise": "exercises/practice/line-up",
                "config_paths": {
                    "solution": solution_rel,
                    "test": test_rel,
                    "example": example_rel,
                },
                "learner_stub_unsolved": True,
                "toml_parsed": True,
                "inclusion_counts": {
                    "before": BASELINE_COUNTS,
                    "after": after_counts,
                    "changed_inclusions": 0,
                },
                "test_run": {
                    "command": test_cmd,
                    "install_exit_code": install_proc.returncode,
                    "test_exit_code": test_proc.returncode,
                    "executed_cases": total_cases,
                    "passed_cases": passed_cases,
                    "failed_cases": failed_cases,
                },
                "selected_cases": [
                    {
                        "uuid": uuid,
                        "description": meta["description"],
                        "input": meta["input"],
                        "expected": meta["expected"],
                        "actual_passed_in_jest": meta["description"] in passed_names,
                        "toml_comment": toml_data[uuid]["comment"],
                    }
                    for uuid, meta in SELECTED_UUIDS.items()
                ],
                "all_passed_cases": passed_names,
                "tool_versions": tool_versions,
            }
            EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
            (EVIDENCE_DIR / "results.json").write_text(
                json.dumps(results_payload, indent=2) + "\n", encoding="utf-8"
            )
            (EVIDENCE_DIR / "test-output.log").write_text(combined_output, encoding="utf-8")

    print("PASS: All checks succeeded.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL (assertion): {exc}", file=sys.stderr)
        sys.exit(1)
