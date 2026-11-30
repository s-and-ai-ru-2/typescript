#!/usr/bin/env python3
"""Verification script for R47-T023 (exercises/practice/etl mutant check and contract hint)."""

from __future__ import annotations

import argparse
import difflib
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
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "etl"
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent

NAMED_CASES = [
    {
        "name": "transforms one value",
        "uuid": "78a7a9f9-4490-4a47-8ee9-5a38bb47d28f",
        "input": {"1": ["A"]},
        "expected": {"a": 1},
    },
    {
        "name": "transforms more values",
        "uuid": "60dbd000-451d-44c7-bdbb-97c73ac1f497",
        "input": {"1": ["A", "E", "I", "O", "U"]},
        "expected": {"a": 1, "e": 1, "i": 1, "o": 1, "u": 1},
    },
    {
        "name": "transforms more keys",
        "uuid": "f5c5de0c-301f-4fdd-a0e5-df97d4214f54",
        "input": {"1": ["A", "E"], "2": ["D", "G"]},
        "expected": {"a": 1, "e": 1, "d": 2, "g": 2},
    },
]

MUTATION_TARGET = "phase1[each.toLowerCase()] = Number.parseInt(key, 10)"
MUTATION_REPLACEMENT = "phase1[each] = Number.parseInt(key, 10)"


def run_cmd(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and return the completed process."""
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def parse_jest_output(output: str) -> tuple[int, int, int, list[str], list[str]]:
    """Extract total, passed, failed counts and passed/failed test names from Jest output."""
    passed_names = re.findall(r"✓\s+(.+?)(?:\s+\(\d+\s+m?s\))?$", output, flags=re.MULTILINE)
    failed_names = re.findall(r"✕\s+(.+?)(?:\s+\(\d+\s+m?s\))?$", output, flags=re.MULTILINE)
    summary_match = re.search(
        r"Tests:\s+(?:(\d+)\s+failed,\s+)?(?:(\d+)\s+skipped,\s+)?(?:(\d+)\s+passed,\s+)?(\d+)\s+total",
        output,
    )
    if not summary_match:
        return 0, 0, 0, passed_names, failed_names
    failed = int(summary_match.group(1) or 0)
    passed = int(summary_match.group(3) or 0)
    total = int(summary_match.group(4) or 0)
    return total, passed, failed, passed_names, failed_names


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


def strip_formatting(code: str) -> str:
    """Remove comments and whitespace to detect formatting-only changes."""
    no_comments = re.sub(r"//.*?$|/\*.*?\*/", "", code, flags=re.MULTILINE | re.DOTALL)
    return re.sub(r"\s+", "", no_comments)


def run_in_temp_copy(
    exercise_dir: pathlib.Path,
    solution_rel: str,
    test_rel: str,
    replacement_code: str,
    env: dict[str, str],
    *,
    force_zero_tests: bool = False,
) -> tuple[int, int, str, list[str]]:
    """Copy exercise to a temp dir, substitute solution code, enable all cases, and run package.json test."""
    with tempfile.TemporaryDirectory(prefix="etl-check-") as tmp_dir:
        temp_ex = pathlib.Path(tmp_dir) / "etl"
        shutil.copytree(exercise_dir, temp_ex)
        (temp_ex / solution_rel).write_text(replacement_code, encoding="utf-8")

        test_file = temp_ex / test_rel
        test_src = test_file.read_text(encoding="utf-8")
        if force_zero_tests:
            test_src = "import { describe } from '@jest/globals'\ndescribe('Transform', () => {})\n"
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
    parser = argparse.ArgumentParser(description="Verify ETL reference and mutant in isolated temp copies.")
    parser.add_argument("--simulate-zero-tests", action="store_true", help="Simulate a zero-test run failure.")
    parser.add_argument("--simulate-nonzero-exit", action="store_true", help="Simulate a non-zero child exit failure.")
    parser.add_argument("--simulate-assertion-failure", action="store_true", help="Simulate an assertion failure.")
    parser.add_argument(
        "--simulate-formatting-mutant",
        action="store_true",
        help="Simulate a formatting-only mutant to verify it is rejected.",
    )
    args = parser.parse_args()
    is_simulation = (
        args.simulate_zero_tests
        or args.simulate_nonzero_exit
        or args.simulate_assertion_failure
        or args.simulate_formatting_mutant
    )

    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    # 1. Verify learner stub is unsolved
    stub_text = (EXERCISE_DIR / solution_rel).read_text(encoding="utf-8")
    if "Remove this line and implement the function" not in stub_text:
        raise AssertionError(f"Learner stub {solution_rel} appears modified or solved.")

    # 2. Verify tests.toml parses
    with (EXERCISE_DIR / ".meta" / "tests.toml").open("rb") as f:
        toml_data = tomllib.load(f)

    # 3. Verify hint and maintenance doc exist
    hints_path = EXERCISE_DIR / ".docs" / "hints.md"
    maint_path = REPO_ROOT / "docs" / "maintenance" / "etl.md"
    if not hints_path.exists():
        raise AssertionError(f"Missing hints file: {hints_path}")
    if not maint_path.exists():
        raise AssertionError(f"Missing maintenance page: {maint_path}")
    if "{ 1: ['A'] }" not in hints_path.read_text(encoding="utf-8"):
        raise AssertionError("hints.md missing small diagnostic input { 1: ['A'] }")

    # 4. Prepare original and mutated reference code
    original_code = (EXERCISE_DIR / example_rel).read_text(encoding="utf-8")
    if args.simulate_formatting_mutant:
        mutated_code = original_code.replace("const phase1:", "const   phase1:") + "\n// formatting only\n"
    else:
        if MUTATION_TARGET not in original_code:
            raise AssertionError(f"Mutation target not found in {example_rel}")
        mutated_code = original_code.replace(MUTATION_TARGET, MUTATION_REPLACEMENT, 1)

    if strip_formatting(original_code) == strip_formatting(mutated_code):
        raise AssertionError("Invalid mutation: formatting-only change does not alter behaviour.")

    mutation_diff = "".join(
        difflib.unified_diff(
            original_code.splitlines(keepends=True),
            mutated_code.splitlines(keepends=True),
            fromfile=f"a/{example_rel}",
            tofile=f"b/{example_rel}",
        )
    )

    env = os.environ.copy()
    env["CI"] = "true"
    env.pop("NODE_OPTIONS", None)

    # 5. Run original reference in isolated temp copy 1
    orig_for_run = "export function transform() { return 123 }\n" if args.simulate_nonzero_exit else original_code
    install_rc, orig_rc, orig_out, test_cmd = run_in_temp_copy(
        EXERCISE_DIR,
        solution_rel,
        test_rel,
        orig_for_run,
        env,
        force_zero_tests=args.simulate_zero_tests,
    )
    if orig_rc != 0:
        print(orig_out)
        print(f"FAIL: original reference child process exited with non-zero code {orig_rc}", file=sys.stderr)
        return 1

    total_cases, passed_cases, failed_cases, passed_names, _ = parse_jest_output(orig_out)
    print(f"Original reference executed test cases: {total_cases} (passed={passed_cases}, failed={failed_cases})")

    if total_cases == 0:
        print("FAIL: zero-test run detected (0 cases executed)", file=sys.stderr)
        return 1
    if failed_cases != 0 or passed_cases != total_cases:
        print("FAIL: not all cases passed against original reference", file=sys.stderr)
        return 1

    if args.simulate_assertion_failure:
        raise AssertionError("Simulated assertion failure: named case check failed")

    for case in NAMED_CASES:
        if case["name"] not in passed_names:
            raise AssertionError(f"Named case did not pass against original reference: {case['name']}")

    # 6. Run mutated reference in isolated temp copy 2
    _, mut_rc, mut_out, _ = run_in_temp_copy(EXERCISE_DIR, solution_rel, test_rel, mutated_code, env)
    mut_total, mut_passed, mut_failed, _, mut_failed_names = parse_jest_output(mut_out)
    print(f"Mutant executed test cases: {mut_total} (passed={mut_passed}, failed={mut_failed}, exit_code={mut_rc})")

    if mut_rc == 0 or mut_failed == 0:
        raise AssertionError("Mutant was not rejected by the test suite!")
    if "transforms one value" not in mut_failed_names:
        raise AssertionError("Expected 'transforms one value' to reject the mutant, but it did not fail.")

    if not is_simulation:
        with tempfile.TemporaryDirectory(prefix="etl-versions-") as vdir:
            vex = pathlib.Path(vdir) / "etl"
            shutil.copytree(EXERCISE_DIR, vex)
            run_cmd(["corepack", "yarn", "install", "--no-immutable"], cwd=vex, env=env)
            tool_versions = get_tool_versions(vex, env)

        results_payload: dict[str, Any] = {
            "task": "R47-T023",
            "exercise": "exercises/practice/etl",
            "config_paths": {
                "solution": solution_rel,
                "test": test_rel,
                "example": example_rel,
            },
            "learner_stub_unsolved": True,
            "toml_parsed": True,
            "toml_case_count": len(toml_data),
            "original_run": {
                "command": test_cmd,
                "install_exit_code": install_rc,
                "test_exit_code": orig_rc,
                "executed_cases": total_cases,
                "passed_cases": passed_cases,
                "failed_cases": failed_cases,
                "named_cases_passed": [c["name"] for c in NAMED_CASES],
                "all_passed_cases": passed_names,
            },
            "mutant_run": {
                "diff": mutation_diff,
                "behavioural_change_verified": True,
                "test_exit_code": mut_rc,
                "executed_cases": mut_total,
                "passed_cases": mut_passed,
                "failed_cases": mut_failed,
                "rejecting_case": "transforms one value",
                "rejecting_uuid": "78a7a9f9-4490-4a47-8ee9-5a38bb47d28f",
                "reduced_input": {"1": ["A"]},
                "expected": {"a": 1},
                "mutant_actual": {"A": 1},
                "failed_cases_list": mut_failed_names,
            },
            "proposed_case_added": False,
            "tool_versions": tool_versions,
        }
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        (EVIDENCE_DIR / "results.json").write_text(json.dumps(results_payload, indent=2) + "\n", encoding="utf-8")
        (EVIDENCE_DIR / "test-output.log").write_text(
            "=== ORIGINAL REFERENCE ===\n" + orig_out + "\n=== MUTATED REFERENCE ===\n" + mut_out,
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
