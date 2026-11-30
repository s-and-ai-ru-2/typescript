#!/usr/bin/env python3
"""Verification and cost-measurement script for R47-T025 (exercises/practice/queen-attack)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import tomllib
from typing import Any


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "queen-attack"
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent

NAMED_CASES = [
    {
        "name": "queen with a valid position",
        "uuid": "3ac4f735-d36c-44c4-a3e2-316f79704203",
        "input": {"white": [2, 2]},
        "expected": "[2, 2]",
    },
    {
        "name": "queen must have positive row",
        "uuid": "4e812d5d-b974-4e38-9a6b-8e0492bfa7be",
        "input": {"white": [-2, 2]},
        "expected": "throws 'Queen must be placed on the board'",
    },
    {
        "name": "queen must have row on board",
        "uuid": "f07b7536-b66b-4f08-beb9-4d70d891d5c8",
        "input": {"white": [8, 4]},
        "expected": "throws 'Queen must be placed on the board'",
    },
]

DOMAIN_INPUTS = [
    {"label": "corner", "white": [0, 0], "black": [0, 3], "comparisons": 8, "branches_taken": 0, "loops": 0},
    {"label": "center", "white": [3, 3], "black": [0, 3], "comparisons": 8, "branches_taken": 0, "loops": 0},
    {"label": "far_edge", "white": [7, 7], "black": [0, 3], "comparisons": 8, "branches_taken": 0, "loops": 0},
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


def measure_invalid_position_timings(env: dict[str, str]) -> list[dict[str, Any]]:
    """Measure invalidPosition in Node across 7 repetitions per valid domain input (algorithm-only)."""
    js_script = r"""
const H = 8, W = 8;
function invalidPosition({ white, black }) {
  if (white[0] < 0 || white[0] >= H || white[1] < 0 || white[1] >= W) return true;
  if (black[0] < 0 || black[0] >= H || black[1] < 0 || black[1] >= W) return true;
  return false;
}
const inputs = [
  { label: 'corner', white: [0, 0], black: [0, 3] },
  { label: 'center', white: [3, 3], black: [0, 3] },
  { label: 'far_edge', white: [7, 7], black: [0, 3] },
];
const REPS = 7, ITERS = 100000;
// Warmup + correctness assertion
for (const inp of inputs) {
  if (invalidPosition(inp) !== false) throw new Error('Unexpected invalidPosition=true for ' + inp.label);
}
for (let k = 0; k < 10000; k++) { invalidPosition(inputs[0]); }
const out = [];
for (const inp of inputs) {
  const nsPerCallSamples = [];
  for (let r = 0; r < REPS; r++) {
    let acc = false;
    const t0 = process.hrtime.bigint();
    for (let i = 0; i < ITERS; i++) { acc = acc || invalidPosition(inp); }
    const dt = Number(process.hrtime.bigint() - t0);
    if (acc) throw new Error('Unexpected true');
    nsPerCallSamples.push(dt / ITERS);
  }
  out.push({ label: inp.label, samples_ns_per_call: nsPerCallSamples });
}
console.log(JSON.stringify(out));
"""
    proc = subprocess.run(["node", "-e", js_script], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Timing script failed: {proc.stderr}")
    raw = json.loads(proc.stdout)
    results = []
    for meta, timing in zip(DOMAIN_INPUTS, raw):
        samples = timing["samples_ns_per_call"]
        results.append({
            **meta,
            "repetitions": len(samples),
            "iterations_per_repetition": 100000,
            "samples_ns_per_call": [round(s, 3) for s in samples],
            "median_ns_per_call": round(statistics.median(samples), 3),
        })
    return results


def run_in_temp_copy(
    exercise_dir: pathlib.Path,
    solution_rel: str,
    test_rel: str,
    solution_code: str,
    env: dict[str, str],
    *,
    force_zero_tests: bool = False,
) -> tuple[int, int, str, list[str], dict[str, str] | None]:
    """Copy exercise to a temp dir, substitute solution code, enable all cases, and run package.json test."""
    with tempfile.TemporaryDirectory(prefix="queen-attack-check-") as tmp_dir:
        temp_ex = pathlib.Path(tmp_dir) / "queen-attack"
        shutil.copytree(exercise_dir, temp_ex)
        (temp_ex / solution_rel).write_text(solution_code, encoding="utf-8")

        test_file = temp_ex / test_rel
        test_src = test_file.read_text(encoding="utf-8")
        if force_zero_tests:
            test_src = "import { describe } from '@jest/globals'\ndescribe('Queens', () => {})\n"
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
        versions = get_tool_versions(temp_ex, env) if test_proc.returncode == 0 and not force_zero_tests else None
        return install_proc.returncode, test_proc.returncode, combined, test_cmd, versions


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify queen-attack reference and measure invalidPosition cost.")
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

    ref_code = (EXERCISE_DIR / example_rel).read_text(encoding="utf-8")
    if args.simulate_nonzero_exit:
        ref_code = "export class QueenAttack { constructor() { return 123 as any } }\n"
    elif args.simulate_broken_ref:
        ref_code = ref_code.replace("if (invalidPosition(fullParams)) {", "if (false) {")

    env = os.environ.copy()
    env["CI"] = "true"
    env.pop("NODE_OPTIONS", None)

    install_rc, test_rc, test_out, test_cmd, tool_versions = run_in_temp_copy(
        EXERCISE_DIR,
        solution_rel,
        test_rel,
        ref_code,
        env,
        force_zero_tests=args.simulate_zero_tests,
    )
    if test_rc != 0:
        print(test_out)
        print(f"FAIL: child test process exited with non-zero code {test_rc}", file=sys.stderr)
        return 1

    total_cases, passed_cases, failed_cases, passed_names = parse_jest_output(test_out)
    print(f"Executed test cases: {total_cases} (passed={passed_cases}, failed={failed_cases})")

    if total_cases == 0:
        print("FAIL: zero-test run detected (0 cases executed)", file=sys.stderr)
        return 1
    if failed_cases != 0 or passed_cases != total_cases:
        print("FAIL: not all executed test cases passed", file=sys.stderr)
        return 1

    if args.simulate_assertion_failure:
        raise AssertionError("Simulated assertion failure: named case check failed")

    for case in NAMED_CASES:
        if case["name"] not in passed_names:
            raise AssertionError(f"Named case did not pass: {case['name']}")

    if not is_simulation:
        # Assert learner stub still fails in isolated copy
        _, stub_rc, _, _, _ = run_in_temp_copy(EXERCISE_DIR, solution_rel, test_rel, stub_code, env)
        if stub_rc == 0:
            raise AssertionError("Learner stub unexpectedly passed tests!")

        timings = measure_invalid_position_timings(env)
        results_payload: dict[str, Any] = {
            "task": "R47-T025",
            "exercise": "exercises/practice/queen-attack",
            "config_paths": {
                "solution": solution_rel,
                "test": test_rel,
                "example": example_rel,
            },
            "learner_stub_unsolved": True,
            "learner_stub_test_exit_code": stub_rc,
            "toml_parsed": True,
            "toml_case_count": len(toml_data),
            "test_run": {
                "command": test_cmd,
                "install_exit_code": install_rc,
                "test_exit_code": test_rc,
                "executed_cases": total_cases,
                "passed_cases": passed_cases,
                "failed_cases": failed_cases,
            },
            "named_cases": [
                {
                    **case,
                    "actual_passed": case["name"] in passed_names,
                }
                for case in NAMED_CASES
            ],
            "all_passed_cases": passed_names,
            "invalidPosition_measurements": timings,
            "tool_versions": tool_versions,
        }
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        (EVIDENCE_DIR / "results.json").write_text(json.dumps(results_payload, indent=2) + "\n", encoding="utf-8")
        (EVIDENCE_DIR / "test-output.log").write_text(test_out, encoding="utf-8")

    print("PASS: All checks succeeded.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL (assertion): {exc}", file=sys.stderr)
        sys.exit(1)
