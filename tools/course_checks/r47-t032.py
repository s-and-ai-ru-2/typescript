#!/usr/bin/env python3
"""Reproducibility and reference-test check for the accumulate exercise."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises" / "practice" / "accumulate"
WORK = ROOT / "work" / "R47-T032"
ANCHOR_CASES = (
    "accumulation empty",
    "accumulate squares",
    "accumulate upcases",
)


def run_command(
    command: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: int = 900,
) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
        return {"returncode": completed.returncode, "output": completed.stdout}
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        return {
            "returncode": 124,
            "output": str(output) + "\nCOMMAND TIMED OUT\n",
        }
    except OSError as error:
        return {"returncode": 127, "output": f"Could not start command: {error}\n"}


def case_names(source: str) -> list[str]:
    return re.findall(r"""\b(?:it|xit)\s*\(\s*['"]([^'"]+)['"]""", source)


def enable_all_cases(source: str) -> str:
    return re.sub(r"\bxit(?=\s*\()", "it", source)


def jest_counts(output: str) -> dict[str, int] | None:
    line = next(
        (item.strip() for item in output.splitlines() if item.strip().startswith("Tests:")),
        None,
    )
    if line is None:
        return None

    def count(label: str) -> int:
        match = re.search(rf"(\d+)\s+{label}\b", line)
        return int(match.group(1)) if match else 0

    total_match = re.search(r"(\d+)\s+total\b", line)
    if total_match is None:
        return None
    return {
        "total": int(total_match.group(1)),
        "passed": count("passed"),
        "failed": count("failed"),
        "skipped": count("skipped"),
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)

    config_path = EXERCISE / ".meta" / "config.json"
    require(config_path.is_file(), f"Missing exercise config: {config_path}")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    files = config["files"]
    solution_rel = files["solution"][0]
    test_rel = files["test"][0]
    example_rel = files["example"][0]
    source_test = EXERCISE / test_rel
    source_solution = EXERCISE / solution_rel
    source_example = EXERCISE / example_rel

    for path in (source_test, source_solution, source_example):
        require(path.is_file(), f"Configured exercise file is missing: {path}")

    maintained_test = source_test.read_text(encoding="utf-8")
    original_names = case_names(maintained_test)
    require(original_names, "No test cases found in the configured test file.")
    for anchor in ANCHOR_CASES:
        require(anchor in original_names, f"Missing required anchor case: {anchor}")

    expected_names = original_names
    enabled_test = enable_all_cases(maintained_test)
    enabled_names = case_names(enabled_test)
    require(enabled_names == expected_names, "Enabling skipped cases changed case names.")
    require(len(enabled_names) == len(expected_names), "A test case was dropped.")

    tests_toml = EXERCISE / ".meta" / "tests.toml"
    package = json.loads((EXERCISE / "package.json").read_text(encoding="utf-8"))
    require("test" in package.get("scripts", {}), "Exercise package.json has no test script.")

    inputs = {
        "task": "R47-T032",
        "exercise": "practice/accumulate",
        "configured_paths": {
            "solution": solution_rel,
            "test": test_rel,
            "example": example_rel,
        },
        "tests_toml_exists": tests_toml.exists(),
        "test_source": test_rel,
        "test_cases": expected_names,
        "anchor_cases": list(ANCHOR_CASES),
        "expected_case_count": len(expected_names),
        "expected_results": {
            "accumulation empty": [],
            "accumulate squares": [1, 4, 9],
            "accumulate upcases": ["HELLO", "WORLD"],
        },
        "test_command": ["corepack", "yarn", "test"],
        "preparation": "copy exercise, substitute proof.ci.ts for solution, enable xit cases",
        "comparison": "prepared maintained test files must be byte-for-byte identical",
    }
    (WORK / "inputs.json").write_text(
        json.dumps(inputs, indent=2) + "\n", encoding="utf-8"
    )

    env = os.environ.copy()
    env.update(
        {
            "CI": "1",
            "JEST_WATCH": "0",
            "FORCE_COLOR": "0",
            "NO_COLOR": "1",
        }
    )

    versions: dict[str, str] = {}
    version_commands = {
        "python": [sys.executable, "--version"],
        "node": ["node", "--version"],
        "corepack": ["corepack", "--version"],
        "yarn": ["corepack", "yarn", "--version"],
    }
    for name, command in version_commands.items():
        result = run_command(command, ROOT, env, timeout=60)
        require(result["returncode"] == 0, f"Could not read {name} version.")
        versions[name] = result["output"].strip()

    outcomes: list[dict[str, Any]] = []
    prepared_test_contents: list[str] = []

    with tempfile.TemporaryDirectory(prefix="r47-t032-accumulate-") as temporary:
        temp_root = Path(temporary)

        for index in (1, 2):
            scratch = temp_root / f"copy-{index}"
            shutil.copytree(
                EXERCISE,
                scratch,
                ignore=shutil.ignore_patterns("node_modules", ".git"),
            )

            scratch_config = json.loads(
                (scratch / ".meta" / "config.json").read_text(encoding="utf-8")
            )
            scratch_solution = scratch / scratch_config["files"]["solution"][0]
            scratch_test = scratch / scratch_config["files"]["test"][0]
            scratch_example = scratch / scratch_config["files"]["example"][0]

            reference_source = scratch_example.read_text(encoding="utf-8")
            scratch_solution.write_text(reference_source, encoding="utf-8")

            prepared_source = enable_all_cases(
                scratch_test.read_text(encoding="utf-8")
            )
            scratch_test.write_text(prepared_source, encoding="utf-8")
            prepared_test_contents.append(prepared_source)

            install = run_command(
                ["corepack", "yarn", "install", "--no-immutable"],
                scratch,
                env,
            )
            (WORK / f"copy-{index}-install-output.txt").write_text(
                install["output"], encoding="utf-8"
            )
            require(
                install["returncode"] == 0,
                f"Copy {index}: dependency installation failed "
                f"with exit code {install['returncode']}.",
            )

            test_result = run_command(
                ["corepack", "yarn", "test"],
                scratch,
                env,
            )
            (WORK / f"copy-{index}-test-output.txt").write_text(
                test_result["output"], encoding="utf-8"
            )
            counts = jest_counts(test_result["output"])
            outcomes.append(
                {
                    "copy": index,
                    "install_returncode": install["returncode"],
                    "test_returncode": test_result["returncode"],
                    "jest_counts": counts,
                }
            )

            require(
                test_result["returncode"] == 0,
                f"Copy {index}: exercise test script failed with "
                f"exit code {test_result['returncode']}.",
            )
            require(counts is not None, f"Copy {index}: Jest did not report test counts.")
            require(
                counts["total"] == len(expected_names),
                f"Copy {index}: ran {counts['total']} tests; expected {len(expected_names)}.",
            )
            require(
                counts["passed"] == len(expected_names)
                and counts["failed"] == 0
                and counts["skipped"] == 0,
                f"Copy {index}: not all expected cases passed: {counts}.",
            )

    require(
        prepared_test_contents[0] == prepared_test_contents[1],
        "The two fresh copies produced different prepared test files.",
    )

    results = {
        "task": "R47-T032",
        "exercise": "practice/accumulate",
        "test_source_is_maintained": True,
        "tests_toml_exists": tests_toml.exists(),
        "generated_timestamp_normalization": "not applicable; no test generator or generated timestamp",
        "prepared_test_files_identical": True,
        "expected_case_names": expected_names,
        "expected_case_count": len(expected_names),
        "runs": outcomes,
        "all_assertions_passed": True,
    }
    (WORK / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    (WORK / "tool-versions.json").write_text(
        json.dumps(versions, indent=2) + "\n", encoding="utf-8"
    )

    summary = (
        f"PASS: {len(expected_names)} cases were enabled and executed in each fresh copy.\n"
        "PASS: both prepared test files were byte-for-byte identical.\n"
        "PASS: both reference runs exited successfully with zero skipped or failed cases.\n"
        f"Evidence saved under {WORK}.\n"
    )
    (WORK / "run-summary.txt").write_text(summary, encoding="utf-8")
    print(summary, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        WORK.mkdir(parents=True, exist_ok=True)
        (WORK / "failure.txt").write_text(
            f"{type(error).__name__}: {error}\n", encoding="utf-8"
        )
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
