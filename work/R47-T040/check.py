#!/usr/bin/env python3
"""Check R47-T040: verify roman-numerals reference tests and contract cases."""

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
        test_file.write_text(
            re.sub(r"\bx(describe|it)\(", r"\1(", test_file.read_text(encoding="utf-8")),
            encoding="utf-8",
        )

        install = subprocess.run(["corepack", "yarn", "install"], cwd=tmp_ex, capture_output=True, text=True)
        if install.returncode != 0:
            raise RuntimeError(f"yarn install failed ({install.returncode}):\n{install.stderr}")

        pkg = json.loads((tmp_ex / "package.json").read_text(encoding="utf-8"))
        run = subprocess.run(
            pkg["scripts"]["test"].split(),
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

        named_cases = ["converts 1", "converts 2", "converts 3"]
        for case in named_cases:
            if case not in combined:
                raise AssertionError(f"Named case missing from test output: {case}")

        # Reproduce the 3 named cases directly against the reference via Node
        ref_abs = tmp_ex / example_rel
        repro = subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                (
                    f"import {{ toRoman }} from {json.dumps(str(ref_abs))};"
                    "console.log(JSON.stringify({1: toRoman(1), 2: toRoman(2), 3: toRoman(3)}));"
                ),
            ],
            capture_output=True,
            text=True,
        )
        if repro.returncode != 0:
            raise RuntimeError(f"Direct reproduction failed:\n{repro.stderr}")
        actual_cases = json.loads(repro.stdout.strip())
        expected_cases = {"1": "I", "2": "II", "3": "III"}
        if actual_cases != expected_cases:
            raise AssertionError(f"Case mismatch: expected={expected_cases}, actual={actual_cases}")

        return {
            "returncode": run.returncode,
            "passed": passed,
            "total": total,
            "named_cases_verified": named_cases,
            "reproduced_cases": {"expected": expected_cases, "actual": actual_cases},
        }


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "roman-numerals"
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

    stub_hash_after = sha256(stub_path)
    assert stub_hash_before == stub_hash_after, "Learner stub was modified!"

    report = {
        "task": "R47-T040",
        "exercise": "exercises/practice/roman-numerals",
        "tool_versions": {
            "node": subprocess.check_output(["node", "-v"], text=True).strip(),
            "yarn": subprocess.check_output(["corepack", "yarn", "--version"], cwd=repo_root / "common", text=True).strip(),
            "python": sys.version.split()[0],
        },
        "stub_sha256": stub_hash_after,
        "tests": test_result,
    }
    (work_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
