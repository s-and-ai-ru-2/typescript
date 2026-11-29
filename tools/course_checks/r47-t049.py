#!/usr/bin/env python3
"""Isolated runner for exercises/practice/ocr-numbers (R47-T049).

Copies the exercise to a temporary directory, substitutes a reference solution
only in that copy, enables the test cases, runs the exercise's own `test`
script and reports the real case count. The working tree is never written to.

Usage: r47-t049.py [--reference FILE] [--select REGEX]

Exit codes
  0    every executed case passed
  1    a test failed or the child process exited non-zero
  2    usage or environment error (bad reference path, yarn install failed)
  3    zero cases executed
  4    the exercise files changed during the run
  130  interrupted
The last line of stdout is `RESULT {json}` with counts, per-case status and versions.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "exercises/practice/ocr-numbers"
PREFIX = "r47t049-"
OK, FAILED, USAGE, ZERO, TAMPERED, INTERRUPTED = 0, 1, 2, 3, 4, 130
TEST_LINE = re.compile(r"^(\s*)(?:xit|it\.skip|it)\((['\"`])(.*?)\2", re.M)


def tree_hash(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            digest.update(str(path.relative_to(root)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def run_cmd(cmd, cwd):
    env = {**os.environ, "CI": "true", "YARN_ENABLE_IMMUTABLE_INSTALLS": "false"}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def first_line(result):
    lines = (result.stdout or result.stderr).strip().splitlines()
    return lines[0] if lines else "?"


def enable_tests(src, select):
    """Turn every xit/it.skip into it, or into it.skip when it does not match `select`."""
    counts = {"selected": 0, "total": 0}

    def repl(match):
        indent, quote, title = match.groups()
        counts["total"] += 1
        keep = select is None or re.search(select, title)
        counts["selected"] += 1 if keep else 0
        return f"{indent}{'it' if keep else 'it.skip'}({quote}{title}{quote}"

    return TEST_LINE.sub(repl, src), counts


def isolated_run(tmp, reference, select):
    config = json.loads((EX / ".meta/config.json").read_text())
    solution, test = config["files"]["solution"][0], config["files"]["test"][0]
    work = tmp / EX.name
    shutil.copytree(EX, work, symlinks=True)           # copies dotfiles
    shutil.copyfile(reference, work / solution)        # reference only in the copy
    test_file = work / test
    src, counts = enable_tests(test_file.read_text(), select)
    test_file.write_text(src)

    install = run_cmd(["corepack", "yarn", "install"], work)
    if install.returncode != 0:
        print(install.stdout + install.stderr, file=sys.stderr)
        return None, USAGE
    child = run_cmd(["corepack", "yarn", "test"], work)  # the exercise's own script
    report = work / "jest.json"
    run_cmd(["corepack", "yarn", "jest", "--no-cache", "--json", f"--outputFile={report}"], work)
    data = json.loads(report.read_text()) if report.exists() else {}
    cases = {a["title"]: a["status"] for f in data.get("testResults", [])
             for a in f["assertionResults"]}
    executed = sum(s in ("passed", "failed") for s in cases.values())
    passed = sum(s == "passed" for s in cases.values())
    print(child.stdout + child.stderr)

    result = {
        "reference": str(reference), "select": select,
        "declared": counts["total"], "selected": counts["selected"],
        "executed": executed, "passed": passed, "child_exit": child.returncode,
        "cases": cases,
        "versions": {
            "python": sys.version.split()[0],
            "node": first_line(run_cmd(["node", "-v"], work)),
            "yarn": first_line(run_cmd(["corepack", "yarn", "--version"], work)),
            "jest": first_line(run_cmd(["corepack", "yarn", "jest", "--version"], work)),
            "typescript": first_line(run_cmd(["corepack", "yarn", "tsc", "--version"], work)),
        },
    }
    if executed == 0:
        code = ZERO
    elif child.returncode != 0 or passed != executed:
        code = FAILED
    else:
        code = OK
    print(f"executed {executed}, passed {passed}, child exit {child.returncode}")
    return result, code


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", help="reference file to test (default: the config's example)")
    parser.add_argument("--select", help="only run cases whose title matches this regex")
    args = parser.parse_args()

    config = json.loads((EX / ".meta/config.json").read_text())
    reference = Path(args.reference) if args.reference else EX / config["files"]["example"][0]
    if not reference.is_file():
        print(f"error: reference not found: {reference}", file=sys.stderr)
        sys.exit(USAGE)

    before = tree_hash(EX)
    tmp = Path(tempfile.mkdtemp(prefix=PREFIX))
    result, code = None, INTERRUPTED
    try:
        result, code = isolated_run(tmp, reference, args.select)
    except KeyboardInterrupt:
        print("interrupted: cleaning up", file=sys.stderr)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if tree_hash(EX) != before:
        print("error: exercise files changed during the run", file=sys.stderr)
        code = TAMPERED
    if result:
        print("RESULT " + json.dumps(result))
    sys.exit(code)


if __name__ == "__main__":
    main()
