#!/usr/bin/env python3
"""Check R47-T036: compare reference and alternative robot-simulator implementations."""

from __future__ import annotations

import hashlib
import json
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
    impl_source: pathlib.Path,
) -> dict:
    with tempfile.TemporaryDirectory() as td:
        tmp_ex = pathlib.Path(td) / exercise_dir.name
        shutil.copytree(exercise_dir, tmp_ex)
        shutil.copy2(common_lock, tmp_ex / "yarn.lock")
        shutil.copy2(impl_source, tmp_ex / solution_rel)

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
            raise RuntimeError(
                f"yarn install failed ({install.returncode}):\n{install.stdout}\n{install.stderr}"
            )

        pkg = json.loads((tmp_ex / "package.json").read_text(encoding="utf-8"))
        test_script = pkg["scripts"]["test"]
        cmd = test_script.split()
        run = subprocess.run(
            cmd,
            cwd=tmp_ex,
            capture_output=True,
            text=True,
            env={**dict(__import__("os").environ), "CI": "true"},
        )
        combined = run.stdout + "\n" + run.stderr
        match = re.search(r"Tests:\s+(\d+)\s+passed,\s+(\d+)\s+total", combined)
        passed = int(match.group(1)) if match else 0
        total = int(match.group(2)) if match else 0

        if run.returncode != 0:
            raise RuntimeError(f"Test run failed ({run.returncode}):\n{combined}")
        if total == 0 or passed != total:
            raise RuntimeError(f"Unexpected test count: passed={passed}, total={total}\n{combined}")

        named_cases = [
            "facing north by default",
            "facing east",
            "facing west, at origin",
        ]
        for case in named_cases:
            if case not in combined:
                raise AssertionError(f"Named case missing from test output: {case}")

        return {
            "returncode": run.returncode,
            "passed": passed,
            "total": total,
            "named_cases_verified": named_cases,
        }


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    exercise_dir = repo_root / "exercises" / "practice" / "robot-simulator"
    common_lock = repo_root / "common" / "yarn.lock"
    work_dir = pathlib.Path(__file__).resolve().parent

    config = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    stub_path = exercise_dir / solution_rel
    stub_hash_before = sha256(stub_path)
    stub_text = stub_path.read_text(encoding="utf-8")
    if "Remove this line and implement the function" not in stub_text:
        raise AssertionError("Learner stub is no longer unsolved!")

    ref_result = run_exercise_tests(
        exercise_dir, common_lock, solution_rel, test_rel, exercise_dir / example_rel
    )
    alt_result = run_exercise_tests(
        exercise_dir, common_lock, solution_rel, test_rel, work_dir / "robot-simulator.alt.ts"
    )

    stub_hash_after = sha256(stub_path)
    assert stub_hash_before == stub_hash_after, "Learner stub was modified!"

    node_ver = subprocess.check_output(["node", "-v"], text=True).strip()
    yarn_ver = subprocess.check_output(["corepack", "yarn", "--version"], cwd=repo_root / "common", text=True).strip()
    py_ver = sys.version.split()[0]

    report = {
        "task": "R47-T036",
        "exercise": "exercises/practice/robot-simulator",
        "tool_versions": {"node": node_ver, "yarn": yarn_ver, "python": py_ver},
        "stub_sha256": stub_hash_after,
        "reference": ref_result,
        "alternative": alt_result,
    }
    (work_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
