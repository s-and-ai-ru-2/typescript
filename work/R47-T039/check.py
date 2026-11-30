#!/usr/bin/env python3
"""Check R47-T039: verify isbn-verifier isolated runner on pass, fail, and zero-test runs."""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "isbn-verifier"
    runner = repo_root / "tools" / "course_checks" / "r47-t039.py"
    work_dir = pathlib.Path(__file__).resolve().parent

    config = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    stub_path = exercise_dir / config["files"]["solution"][0]
    stub_hash_initial = sha256(stub_path)
    if "Remove this line and implement the function" not in stub_path.read_text(encoding="utf-8"):
        raise AssertionError("Learner stub is no longer unsolved!")

    # 1. Real reference run (must pass)
    pass_proc = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True)
    if pass_proc.returncode != 0:
        raise RuntimeError(f"Real reference run failed:\n{pass_proc.stderr}")
    pass_json = json.loads(pass_proc.stdout)
    assert pass_json["total"] > 0 and pass_json["passed"] == pass_json["total"]
    assert sha256(stub_path) == stub_hash_initial, "Stub changed after pass run!"

    # Also verify named cases are in the test file
    test_text = (exercise_dir / config["files"]["test"][0]).read_text(encoding="utf-8")
    named_cases = [
        "valid isbn",
        "invalid isbn check digit",
        "valid isbn with a check digit of 10",
    ]
    for case in named_cases:
        if case not in test_text:
            raise AssertionError(f"Named case missing from test file: {case}")

    # 2. Deliberately failing reference run (must fail non-zero)
    with tempfile.NamedTemporaryFile("w", suffix=".ts", delete=False) as tf:
        tf.write("export function isValid(_isbn: string): boolean {\n  return false\n}\n")
        bad_impl = pathlib.Path(tf.name)
    try:
        fail_proc = subprocess.run(
            [sys.executable, str(runner), "--solution", str(bad_impl)],
            capture_output=True,
            text=True,
        )
    finally:
        bad_impl.unlink(missing_ok=True)
    if fail_proc.returncode == 0:
        raise AssertionError("Deliberately failing reference unexpectedly exited 0!")
    assert sha256(stub_path) == stub_hash_initial, "Stub changed after fail run!"

    # 3. Zero-test run (must fail non-zero)
    zero_proc = subprocess.run(
        [sys.executable, str(runner), "--empty-tests"],
        capture_output=True,
        text=True,
    )
    if zero_proc.returncode == 0:
        raise AssertionError("Zero-test run unexpectedly exited 0!")
    assert sha256(stub_path) == stub_hash_initial, "Stub changed after zero-test run!"

    report = {
        "task": "R47-T039",
        "exercise": "exercises/practice/isbn-verifier",
        "tool_versions": {
            "node": subprocess.check_output(["node", "-v"], text=True).strip(),
            "yarn": subprocess.check_output(["corepack", "yarn", "--version"], cwd=repo_root / "common", text=True).strip(),
            "python": sys.version.split()[0],
        },
        "stub_sha256": stub_hash_initial,
        "reference_run": {**pass_json, "returncode": pass_proc.returncode, "named_cases_verified": named_cases},
        "failing_reference_run": {"returncode": fail_proc.returncode},
        "zero_test_run": {"returncode": zero_proc.returncode},
    }
    (work_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
