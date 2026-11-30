#!/usr/bin/env python3
"""Isolated test runner for exercises/practice/isbn-verifier."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


def run_isolated(
    exercise_dir: pathlib.Path,
    common_lock: pathlib.Path,
    solution_override: pathlib.Path | None = None,
    empty_tests: bool = False,
) -> dict:
    config = json.loads((exercise_dir / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    with tempfile.TemporaryDirectory(prefix="isbn_verifier_") as td:
        tmp_ex = pathlib.Path(td) / exercise_dir.name
        shutil.copytree(exercise_dir, tmp_ex)
        shutil.copy2(common_lock, tmp_ex / "yarn.lock")

        impl_src = solution_override if solution_override is not None else (tmp_ex / example_rel)
        shutil.copy2(impl_src, tmp_ex / solution_rel)

        test_file = tmp_ex / test_rel
        if empty_tests:
            test_file.write_text(
                "import { describe } from '@jest/globals'\ndescribe('empty', () => {})\n",
                encoding="utf-8",
            )
        else:
            text = test_file.read_text(encoding="utf-8")
            test_file.write_text(re.sub(r"\bx(describe|it)\(", r"\1(", text), encoding="utf-8")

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
        match = re.search(r"Tests:\s+(?:(\d+)\s+failed,\s+)?(\d+)\s+passed,\s+(\d+)\s+total", combined)
        if match:
            passed = int(match.group(2))
            total = int(match.group(3))
        else:
            total_match = re.search(r"Tests:\s+.*?(\d+)\s+total", combined)
            passed = 0
            total = int(total_match.group(1)) if total_match else 0

        if run.returncode != 0:
            raise RuntimeError(f"Test run failed ({run.returncode}):\n{combined}")
        if total == 0:
            raise RuntimeError(f"Zero tests executed!\n{combined}")
        if passed != total:
            raise RuntimeError(f"Not all tests passed: passed={passed}, total={total}\n{combined}")

        return {
            "returncode": run.returncode,
            "passed": passed,
            "total": total,
            "output": combined,
        }


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--solution",
        type=pathlib.Path,
        default=None,
        help="Optional replacement solution file (defaults to .meta/config.json example).",
    )
    parser.add_argument(
        "--empty-tests",
        action="store_true",
        help="Simulate a zero-test selection to verify zero-test failure handling.",
    )
    args = parser.parse_args()

    exercise_dir = repo_root / "exercises" / "practice" / "isbn-verifier"
    common_lock = repo_root / "common" / "yarn.lock"

    try:
        result = run_isolated(exercise_dir, common_lock, args.solution, args.empty_tests)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"status": "ok", "passed": result["passed"], "total": result["total"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
