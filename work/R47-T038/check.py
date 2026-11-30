#!/usr/bin/env python3
"""Check R47-T038: verify dnd-character metadata checker, invalid fixtures, and reference tests."""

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


def run_checker(checker: pathlib.Path, config_path: pathlib.Path, exercise_dir: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(checker), "--config", str(config_path), "--exercise-dir", str(exercise_dir)],
        capture_output=True,
        text=True,
    )


def test_invalid_fixtures(checker: pathlib.Path, exercise_dir: pathlib.Path) -> list[dict]:
    real_cfg = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    fixtures = [
        ("missing_reference", {"example": [".meta/missing.ci.ts"]}, "Missing example file"),
        ("missing_test", {"test": ["missing.test.ts"]}, "Missing test file"),
        ("outside_exercise", {"solution": ["../outside.ts"]}, "parent-traversal"),
    ]
    results = []
    with tempfile.TemporaryDirectory() as td:
        for name, override, expected_substr in fixtures:
            cfg = json.loads(json.dumps(real_cfg))
            cfg["files"].update(override)
            cfg_path = pathlib.Path(td) / f"{name}.json"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            proc = run_checker(checker, cfg_path, exercise_dir)
            if proc.returncode == 0:
                raise AssertionError(f"Invalid fixture '{name}' unexpectedly passed!")
            if expected_substr not in proc.stderr:
                raise AssertionError(
                    f"Fixture '{name}' failed with unexpected stderr: {proc.stderr}"
                )
            results.append({"fixture": name, "returncode": proc.returncode, "stderr": proc.stderr.strip()})
    return results


def run_exercise_tests(exercise_dir: pathlib.Path, common_lock: pathlib.Path, config: dict) -> dict:
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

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

        named_cases = [
            "Ability modifier for score 3 is -4",
            "Ability modifier for score 4 is -3",
            "Ability modifier for score 5 is -3",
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
    exercise_dir = repo_root / "exercises" / "practice" / "dnd-character"
    common_lock = repo_root / "common" / "yarn.lock"
    checker = repo_root / "tools" / "course_checks" / "r47-t038.py"
    work_dir = pathlib.Path(__file__).resolve().parent

    config_path = exercise_dir / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    stub_path = exercise_dir / config["files"]["solution"][0]
    stub_hash_before = sha256(stub_path)
    if "Remove this line and implement the function" not in stub_path.read_text(encoding="utf-8"):
        raise AssertionError("Learner stub is no longer unsolved!")

    real_proc = run_checker(checker, config_path, exercise_dir)
    if real_proc.returncode != 0:
        raise RuntimeError(f"Real config failed checker:\n{real_proc.stderr}")

    fixture_results = test_invalid_fixtures(checker, exercise_dir)
    test_result = run_exercise_tests(exercise_dir, common_lock, config)

    stub_hash_after = sha256(stub_path)
    assert stub_hash_before == stub_hash_after, "Learner stub was modified!"

    report = {
        "task": "R47-T038",
        "exercise": "exercises/practice/dnd-character",
        "tool_versions": {
            "node": subprocess.check_output(["node", "-v"], text=True).strip(),
            "yarn": subprocess.check_output(["corepack", "yarn", "--version"], cwd=repo_root / "common", text=True).strip(),
            "python": sys.version.split()[0],
        },
        "stub_sha256": stub_hash_after,
        "real_config": json.loads(real_proc.stdout),
        "invalid_fixtures": fixture_results,
        "tests": test_result,
    }
    (work_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
