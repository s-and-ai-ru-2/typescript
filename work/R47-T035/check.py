
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/darts"
WORK = Path(__file__).resolve().parent


def run_command(command, cwd=None, env=None):
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def version(command):
    result = run_command(command, cwd=ROOT)
    if result.returncode != 0:
        raise RuntimeError(f"Could not get version: {' '.join(command)}")
    return result.stdout.strip()


def score_reference(x, y):
    distance = math.sqrt(x * x + y * y)

    if distance > 10:
        return 0
    if distance > 5:
        return 1
    if distance > 1:
        return 5
    return 10


def read_cases(test_file):
    source = test_file.read_text()

    pattern = re.compile(
        r"(?:it|xit)\(\s*(['\"])(.*?)\1\s*,\s*"
        r"\(\)\s*=>\s*\{\s*expect\(score\(\s*([^,]+),\s*([^)]+)"
        r"\s*\)\)\.toEqual\(\s*([^)]+)\s*\)",
        re.DOTALL,
    )

    cases = []

    for match in pattern.finditer(source):
        name = match.group(2)
        x = float(match.group(3).strip())
        y = float(match.group(4).strip())
        expected = float(match.group(5).strip())
        actual = score_reference(x, y)

        assert actual == expected, (
            f"{name}: expected {expected}, got {actual}"
        )

        cases.append({
            "case": name,
            "input": {"x": x, "y": y},
            "expected": expected,
            "reference_calculated": actual,
            "reference_matches_expected": actual == expected,
        })

    if not cases:
        raise AssertionError("No test cases could be read")

    return cases


def main():
    WORK.mkdir(parents=True, exist_ok=True)

    config_path = EXERCISE / ".meta/config.json"
    config = json.loads(config_path.read_text())

    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    if not solution_files or not test_files or not example_files:
        raise AssertionError("Solution, test, or example paths are missing")

    original_test = EXERCISE / test_files[0]
    cases = read_cases(original_test)

    with tempfile.TemporaryDirectory(prefix="darts-check-") as temporary:
        temp_exercise = Path(temporary) / "darts"

        # Copy the exercise, including hidden files.
        shutil.copytree(EXERCISE, temp_exercise)

        reference = temp_exercise / example_files[0]
        temporary_solution = temp_exercise / solution_files[0]
        temporary_test = temp_exercise / test_files[0]

        if not reference.is_file():
            raise FileNotFoundError(reference)

        # Replace the learner solution only in the temporary copy.
        shutil.copy2(reference, temporary_solution)

        # Enable disabled tests only in the temporary copy.
        test_source = temporary_test.read_text()
        test_source, enabled_count = re.subn(
            r"\bxit\s*\(", "it(", test_source
        )
        temporary_test.write_text(test_source)

        if enabled_count == 0:
            raise AssertionError("No disabled tests were enabled")

        env = os.environ.copy()
        env["CI"] = "1"
        env["FORCE_COLOR"] = "0"

        # Install dependencies without CI immutable-lockfile mode.
        install_env = env.copy()
        install_env.pop("CI", None)
        install_env["YARN_ENABLE_IMMUTABLE_INSTALLS"] = "false"

        install = run_command(
            ["corepack", "yarn", "install"],
            cwd=temp_exercise,
            env=install_env,
        )

        (WORK / "install-output.txt").write_text(install.stdout)

        if install.returncode != 0:
            raise AssertionError(
                f"Temporary dependency installation failed: "
                f"{install.returncode}"
            )

        # Run the exercise package's own test script with CI enabled.
        result = run_command(
            ["corepack", "yarn", "test"],
            cwd=temp_exercise,
            env=env,
        )

        output = result.stdout
        (WORK / "test-output.txt").write_text(output)

        count_match = re.search(
            r"Tests:\s+(\d+)\s+passed,\s+(\d+)\s+total",
            output,
        )

        evidence = {
            "exercise": "practice/darts",
            "input_domain": "One dart toss: two real coordinates (x, y)",
            "cases": cases,
            "enabled_disabled_cases": enabled_count,
            "test_command": "corepack yarn test (CI=1)",
            "child_return_code": result.returncode,
            "test_output": output,
        }

        (WORK / "results.json").write_text(
            json.dumps(evidence, indent=2)
        )

        versions = {
            "python": version(["python3", "--version"]),
            "node": version(["node", "--version"]),
            "yarn": version(["corepack", "yarn", "--version"]),
        }

        (WORK / "tool-versions.json").write_text(
            json.dumps(versions, indent=2)
        )

        if result.returncode != 0:
            raise AssertionError(
                f"Exercise test command failed with code {result.returncode}"
            )

        if count_match is None:
            raise AssertionError("Could not find the Jest test count")

        passed = int(count_match.group(1))
        total = int(count_match.group(2))

        if total == 0:
            raise AssertionError("Zero tests were executed")

        if passed != total:
            raise AssertionError(
                f"Not all tests passed: {passed}/{total}"
            )

        if total != len(cases):
            raise AssertionError(
                f"Test count mismatch: Jest ran {total}, "
                f"but {len(cases)} cases were read"
            )

        print(f"PASS: {passed}/{total} exercise tests passed.")
        print(f"PASS: {len(cases)} input/result records checked.")
        print("Evidence saved in work/R47-T035/.")


if __name__ == "__main__":
    main()
