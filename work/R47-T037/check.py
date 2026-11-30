#!/usr/bin/env python3
"""Check R47-T037: verify prism reference tests and union-narrowing micro-examples."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_exercise_tests(
    exercise_dir: pathlib.Path,
    common_lock: pathlib.Path,
    solution_rel: str,
    test_rel: str,
    example_rel: str,
) -> dict:
    with tempfile.TemporaryDirectory() as td:
        tmp_ex = pathlib.Path(td) / exercise_dir.name
        shutil.copytree(exercise_dir, tmp_ex)
        shutil.copy2(common_lock, tmp_ex / "yarn.lock")
        shutil.copy2(tmp_ex / example_rel, tmp_ex / solution_rel)

        test_file = tmp_ex / test_rel
        test_text = test_file.read_text(encoding="utf-8")
        enabled_text = re.sub(r"\bx(describe|it)\(", r"\1(", test_text)
        test_file.write_text(enabled_text, encoding="utf-8")

        install = subprocess.run(
            ["corepack", "yarn", "install"],
            cwd=tmp_ex,
            capture_output=True,
            text=True,
        )
        if install.returncode != 0:
            raise RuntimeError(f"yarn install failed ({install.returncode}):\n{install.stderr}")

        pkg = json.loads((tmp_ex / "package.json").read_text(encoding="utf-8"))
        cmd = pkg["scripts"]["test"].split()
        run = subprocess.run(
            cmd,
            cwd=tmp_ex,
            capture_output=True,
            text=True,
            env={**os.environ, "CI": "true"},
        )
        combined = run.stdout + "\n" + run.stderr
        match = re.search(r"Tests:\s+(\d+)\s+passed,\s+(\d+)\s+total", combined)
        passed = int(match.group(1)) if match else 0
        total = int(match.group(2)) if match else 0

        if run.returncode != 0:
            raise RuntimeError(f"Test run failed ({run.returncode}):\n{combined}")
        if total == 0 or passed != total:
            raise RuntimeError(f"Unexpected test count: passed={passed}, total={total}")

        named_cases = ["zero prisms", "one prism one hit", "one prism zero hits"]
        for case in named_cases:
            if case not in combined:
                raise AssertionError(f"Named case missing from test output: {case}")

        return {
            "returncode": run.returncode,
            "passed": passed,
            "total": total,
            "named_cases_verified": named_cases,
        }


def run_micro_examples(work_dir: pathlib.Path, hints_path: pathlib.Path) -> dict:
    micro_path = work_dir / "micro_examples.ts"
    res = subprocess.run(
        ["node", str(micro_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"micro_examples.ts failed ({res.returncode}):\n{res.stderr}")

    actual = json.loads(res.stdout.strip())
    expected = {
        "pickNearestHit": 2,
        "pickNearestEmpty": None,
        "pitfallFalsyZero": "none",
        "strictZero": "hit:0",
    }
    if actual != expected:
        raise AssertionError(f"Micro-example mismatch: expected={expected}, actual={actual}")

    hints_text = hints_path.read_text(encoding="utf-8")
    for token in ["Expected output: 2", "Expected output: null", "Expected output: none", "Expected output: hit:0"]:
        if token not in hints_text:
            raise AssertionError(f"Hints file missing expected output text: {token}")

    return {"expected": expected, "actual": actual}


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "prism"
    common_lock = repo_root / "common" / "yarn.lock"
    work_dir = pathlib.Path(__file__).resolve().parent

    config = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    stub_path = exercise_dir / solution_rel
    stub_hash_before = sha256(stub_path)
    if "Remove this line and implement the function" not in stub_path.read_text(encoding="utf-8"):
        raise AssertionError("Learner stub is no longer unsolved!")

    test_result = run_exercise_tests(exercise_dir, common_lock, solution_rel, test_rel, example_rel)
    micro_result = run_micro_examples(work_dir, exercise_dir / ".docs" / "hints.md")

    stub_hash_after = sha256(stub_path)
    assert stub_hash_before == stub_hash_after, "Learner stub was modified!"

    report = {
        "task": "R47-T037",
        "exercise": "exercises/practice/prism",
        "tool_versions": {
            "node": subprocess.check_output(["node", "-v"], text=True).strip(),
            "yarn": subprocess.check_output(["corepack", "yarn", "--version"], cwd=repo_root / "common", text=True).strip(),
            "python": sys.version.split()[0],
        },
        "stub_sha256": stub_hash_after,
        "tests": test_result,
        "micro_examples": micro_result,
    }
    (work_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
