#!/usr/bin/env python3
"""R47-T041 check for the raindrops exercise.

Usage (from anywhere):
    python3 work/R47-T041/check.py              full check
    python3 work/R47-T041/check.py --self-test  only test the pass/fail logic

What the full check does:
  1. Parses .meta/tests.toml and compares included/excluded counts with the
     counts recorded before this task (18 entries, 18 included, 0 excluded).
  2. Verifies each of the three reviewed UUIDs has a rationale (`comment`)
     that names its test, and that the test exists in the test file.
  3. Copies the exercise (dotfiles included) to a temp dir, enables every test
     case in the copy, installs dependencies there, then runs the package test
     script (`corepack yarn test`) with watch mode off:
       - first with the learner stub, which must fail;
       - then with the reference solution swapped in (only in the copy), which
         must pass and execute exactly as many cases as the test file declares.
     A zero-test run, a non-zero exit or an assertion failure is a failure.
  4. Writes evidence (inputs, expected vs actual, tool versions, counts, raw
     runner logs) next to this script.

Needs: Python 3.11+ (tomllib), Node + Corepack, and network access so that
Corepack can fetch the pinned Yarn and Yarn can install the dev dependencies.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        tomllib = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # work/R47-T041/check.py -> repository root
EXERCISE = ROOT / "exercises" / "practice" / "raindrops"

# Counts in tests.toml before this task started.
BEFORE = {"entries": 18, "included": 18, "excluded": 0}
STUB_MARKER = "Remove this line and implement the function"

TARGETS = [
    {"uuid": "1575d549-e502-46d4-a8e1-6b7bec6123d8", "input": 1, "expected": "1"},
    {"uuid": "1f51a9f9-4895-4539-b182-d7b0a5ab2913", "input": 3, "expected": "Pling"},
    {"uuid": "2d9bfae5-2b21-4bcd-9629-c8c0e388f3e0", "input": 5, "expected": "Plang"},
]

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
CASE = re.compile(
    r"""\b(?:x?it)\(\s*(['"])(?P<name>[^'"]+)\1\s*,\s*\(\)\s*=>\s*"""
    r"""expect\(convert\((?P<n>\d+)\)\)\.toEqual\((['"])(?P<exp>[^'"]*)\4\)"""
)

ACTUALS_JS = """\
import { pathToFileURL } from 'node:url'
const [, , file, inputs] = process.argv
const { convert } = await import(pathToFileURL(file).href)
console.log(JSON.stringify(JSON.parse(inputs).map((n) => convert(n))))
"""


# ---------------------------------------------------------------- pure logic

def parse_jest_summary(output):
    """Return {'failed','skipped','todo','passed','total'} or None."""
    text = ANSI.sub("", output)
    match = re.search(r"^Tests:\s+(.+)$", text, re.MULTILINE)
    if not match:
        return None
    counts = {"failed": 0, "skipped": 0, "todo": 0, "passed": 0, "total": 0}
    for number, label in re.findall(
        r"(\d+) (failed|skipped|todo|passed|total)", match.group(1)
    ):
        counts[label] = int(number)
    return counts


def judge_reference(returncode, output, expected):
    """Problems for the reference run. Empty list means it passed."""
    problems = []
    summary = parse_jest_summary(output)
    if returncode != 0:
        problems.append(f"child exited with code {returncode}")
    if summary is None:
        problems.append(
            "no Jest 'Tests:' summary found (zero-test run, or the runner "
            "stopped before Jest ran)"
        )
        return problems, None
    if summary["total"] == 0:
        problems.append("zero-test run: Jest executed 0 cases")
    else:
        if summary["failed"]:
            problems.append(f"assertion failure: {summary['failed']} case(s) failed")
        if summary["skipped"] or summary["todo"]:
            problems.append(
                f"{summary['skipped'] + summary['todo']} case(s) skipped, "
                "all cases must be enabled"
            )
        if summary["passed"] != expected:
            problems.append(
                f"executed {summary['passed']} passing case(s), expected {expected}"
            )
    return problems, summary


def judge_stub(returncode, output, expected):
    """Problems for the learner-stub run. The stub must NOT pass."""
    summary = parse_jest_summary(output)
    if returncode == 0:
        return ["learner stub exited 0, it must stay unsolved"], summary
    if summary and summary["passed"] == expected and not summary["failed"]:
        return ["learner stub passed every case, it must stay unsolved"], summary
    return [], summary


def enable_all_cases(src):
    """Same idea as scripts/helpers.mjs: xit/xtest -> it, xdescribe -> describe.
    `.skip` is deliberately left alone (and later reported if present)."""
    src = re.sub(r"\bx(?:test|it)\(", "it(", src)
    src = re.sub(r"\bxdescribe\(", "describe(", src)
    src = re.sub(r"\bx(?:test|it|describe),\s?", "", src)
    src = re.sub(r",\s?x(?:test|it|describe)\s?\}", " }", src)
    return src


def count_cases(src):
    return len(re.findall(r"\b(?:it|test)\(", src))


def leftover_skips(src):
    return re.findall(r"\b(?:it|test|describe)\.skip\(|\bx(?:it|test|describe)\b", src)


def parse_cases(src):
    return [
        {"name": m["name"], "input": int(m["n"]), "expected": m["exp"]}
        for m in CASE.finditer(src)
    ]


def toml_counts(entries):
    excluded = sorted(u for u, v in entries.items() if v.get("include") is False)
    return {
        "entries": len(entries),
        "included": len(entries) - len(excluded),
        "excluded": len(excluded),
    }


# ------------------------------------------------------------------ helpers

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_toml(path):
    if tomllib is None:
        raise SystemExit("Python 3.11+ (tomllib) or the 'tomli' package is needed to parse tests.toml")
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    return {k: v for k, v in data.items() if isinstance(v, dict)}


def run(cmd, cwd, env, timeout, merge=True):
    try:
        p = subprocess.run(
            cmd, cwd=cwd, env=env, text=True, encoding="utf-8", errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT if merge else subprocess.PIPE,
            timeout=timeout,
        )
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s: {' '.join(map(str, cmd))}"
    except FileNotFoundError:
        return 127, f"command not found: {cmd[0]}"


def child_env():
    env = dict(os.environ)
    env.update({
        "CI": "1",                              # Jest never enters watch mode
        "NO_COLOR": "1",
        "FORCE_COLOR": "0",
        "COREPACK_ENABLE_DOWNLOAD_PROMPT": "0",
        "YARN_ENABLE_IMMUTABLE_INSTALLS": "false",  # exercise yarn.lock is empty
        "YARN_ENABLE_TELEMETRY": "0",
    })
    return env


def load_config():
    cfg = json.loads((EXERCISE / ".meta" / "config.json").read_text(encoding="utf-8"))
    files = cfg["files"]
    return {
        "solution": files["solution"][0],
        "test": files["test"][0],
        "example": files["example"][0],
    }


def tool_versions(corepack, copy_dir, env, installed):
    def first_line(cmd, cwd):
        rc, out = run(cmd, cwd, env, 120)
        line = out.strip().splitlines()[0] if out.strip() else ""
        return line if rc == 0 and line else f"unavailable (exit {rc})"

    versions = {"python": sys.version.split()[0], "platform": sys.platform}
    node = shutil.which("node")
    versions["node"] = first_line([node, "--version"], HERE) if node else "not found"
    if corepack:
        versions["corepack"] = first_line([corepack, "--version"], HERE)
        if installed:
            for name in ("yarn", "jest", "tsc"):
                cmd = [corepack, "yarn", "--version"] if name == "yarn" else [corepack, "yarn", name, "--version"]
                versions[name] = first_line(cmd, copy_dir)
        else:
            versions["yarn/jest/tsc"] = "not available (dependency install did not succeed)"
    else:
        versions["corepack"] = "not found"
    return versions


def collect_actuals(node, solution_file, cases, helper_dir, env):
    """Call the swapped-in reference directly (Node type stripping, no deps)."""
    if not node:
        return None, "node not found"
    helper = helper_dir / "actuals.mjs"
    helper.write_text(ACTUALS_JS, encoding="utf-8")
    inputs = [c["input"] for c in cases]
    rc, out = run(
        [node, "--experimental-strip-types", str(helper), str(solution_file), json.dumps(inputs)],
        helper_dir, env, 60, merge=False,
    )
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if rc != 0 or not lines:
        return None, f"node could not run the reference directly (exit {rc}; needs Node 22.6+)"
    try:
        return json.loads(lines[-1]), None
    except json.JSONDecodeError:
        return None, "could not parse node output"


# -------------------------------------------------------------------- checks

def static_checks(entries, cases, problems):
    after = toml_counts(entries)
    if after != BEFORE:
        problems.append(f"tests.toml counts changed: before {BEFORE}, after {after}")
    by_input = {c["input"]: c for c in cases}
    for t in TARGETS:
        entry = entries.get(t["uuid"])
        label = t["uuid"][:8]
        if entry is None:
            problems.append(f"{label}: UUID missing from tests.toml")
            continue
        if entry.get("include") is False:
            problems.append(f"{label}: is excluded, this task expects it included")
        if f"sound for {t['input']} " not in entry.get("description", ""):
            problems.append(f"{label}: description does not match input {t['input']}")
        case = by_input.get(t["input"])
        if case is None or case["expected"] != t["expected"]:
            problems.append(f"{label}: no test for convert({t['input']}) -> {t['expected']!r}")
        comment = entry.get("comment", "")
        name = f"converts {t['input']}"
        if not comment.strip():
            problems.append(f"{label}: no rationale (`comment`) in tests.toml")
        else:
            if f"'{name}'" not in comment:
                problems.append(f"{label}: rationale does not name the test '{name}'")
            if f"'{t['expected']}'" not in comment:
                problems.append(f"{label}: rationale does not state the expected '{t['expected']}'")
            if "%" not in comment:
                problems.append(f"{label}: rationale does not cite the % operation")
    return after


def coverage_notes(entries, cases):
    test_inputs = {c["input"] for c in cases}
    toml_inputs, unmapped = {}, []
    for uuid, entry in entries.items():
        m = re.search(r"sound for (\d+) is", entry.get("description", ""))
        if m:
            toml_inputs[int(m.group(1))] = uuid
        else:
            unmapped.append(entry.get("description", uuid))
    return {
        "toml_entries_without_a_test": sorted(n for n in toml_inputs if n not in test_inputs),
        "toml_entries_not_auto_mapped": unmapped,
        "tests_without_a_toml_entry": sorted(test_inputs - set(toml_inputs)),
    }


def full_check():
    problems = []
    cfg = load_config()
    solution = EXERCISE / cfg["solution"]
    test_file = EXERCISE / cfg["test"]
    example = EXERCISE / cfg["example"]
    for p in (solution, test_file, example):
        if not p.is_file():
            raise SystemExit(f"missing file named in .meta/config.json: {p}")

    entries = read_toml(EXERCISE / ".meta" / "tests.toml")
    test_src = test_file.read_text(encoding="utf-8")
    cases = parse_cases(test_src)

    stub_hash = sha256(solution)
    if STUB_MARKER not in solution.read_text(encoding="utf-8"):
        problems.append("learner stub no longer contains its 'Remove this line' marker")

    after = static_checks(entries, cases, problems)
    enabled_src = enable_all_cases(test_src)
    expected_count = count_cases(enabled_src)
    if leftover_skips(enabled_src):
        problems.append(f"skipped cases remain after enabling: {leftover_skips(enabled_src)}")
    if len(cases) != expected_count:
        print(f"note: {expected_count} cases declared, {len(cases)} parsed for the evidence table")
    print(f"tests.toml: {after['entries']} entries, {after['included']} included, "
          f"{after['excluded']} excluded (before: {BEFORE['entries']}/{BEFORE['included']}/{BEFORE['excluded']})")
    print(f"test file: {expected_count} cases once all are enabled")

    corepack = shutil.which("corepack")
    node = shutil.which("node")
    env = child_env()
    runs = {}
    actuals, actuals_note = None, None
    installed = False
    copy_dir = None

    with tempfile.TemporaryDirectory(prefix="r47-t041-") as tmp:
        tmp = Path(tmp)
        copy_dir = tmp / "raindrops"
        # copytree copies dotfiles (.meta, .yarnrc.yml, ...), unlike `cp dir/*`.
        shutil.copytree(EXERCISE, copy_dir, symlinks=True,
                        ignore=shutil.ignore_patterns("node_modules"))
        if not (copy_dir / ".meta" / "config.json").is_file():
            problems.append("dotfiles were not copied (.meta/config.json missing in the copy)")
        copy_test = copy_dir / cfg["test"]
        copy_test.write_text(enabled_src, encoding="utf-8")

        if corepack is None:
            problems.append("corepack not found (it ships with Node); cannot run the package test script")
        else:
            print("installing dependencies in the copy (needs network) ...")
            rc, out = run([corepack, "yarn", "install"], copy_dir, env, 900)
            (HERE / "install.log").write_text(out, encoding="utf-8")
            installed = rc == 0
            if not installed:
                problems.append(f"dependency install failed (exit {rc}); see work/R47-T041/install.log")

        if installed:
            print("running the learner stub (must fail) ...")
            rc, out = run([corepack, "yarn", "test"], copy_dir, env, 600)
            (HERE / "runner-stub.log").write_text(out, encoding="utf-8")
            stub_problems, stub_summary = judge_stub(rc, out, expected_count)
            runs["stub"] = {"returncode": rc, "jest_summary": stub_summary,
                            "problems": stub_problems, "log": "runner-stub.log"}
            problems += [f"stub: {p}" for p in stub_problems]

        # Swap the reference in, in the copy only.
        shutil.copyfile(copy_dir / cfg["example"], copy_dir / cfg["solution"])

        if installed:
            print("running the reference solution, all cases enabled ...")
            rc, out = run([corepack, "yarn", "test"], copy_dir, env, 600)
            (HERE / "runner-reference.log").write_text(out, encoding="utf-8")
            ref_problems, ref_summary = judge_reference(rc, out, expected_count)
            runs["reference"] = {"returncode": rc, "jest_summary": ref_summary,
                                 "problems": ref_problems, "log": "runner-reference.log"}
            problems += [f"reference: {p}" for p in ref_problems]
            executed = ref_summary["passed"] if ref_summary else 0
            print(f"executed cases: {executed} passed, expected {expected_count}")

        helper_dir = tmp / "helpers"
        helper_dir.mkdir()
        actuals, actuals_note = collect_actuals(node, copy_dir / cfg["solution"], cases, helper_dir, env)
        versions = tool_versions(corepack, copy_dir, env, installed)

    # The check itself must not have changed the learner stub.
    if sha256(solution) != stub_hash:
        problems.append("the learner stub changed during the run")
    if shutil.which("git"):
        rc, _ = run(["git", "diff", "--quiet", "HEAD", "--", str(solution)], ROOT, env, 30)
        if rc == 1:
            problems.append("learner stub differs from the committed version")

    table = []
    if actuals:
        for case, actual in zip(cases, actuals):
            table.append({"test": case["name"], "input": case["input"],
                          "expected": case["expected"], "actual": actual,
                          "match": actual == case["expected"]})
        bad = [r for r in table if not r["match"]]
        if bad:
            problems.append(f"reference returned unexpected values for {[r['input'] for r in bad]}")

    evidence = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files_from_config": cfg,
        "counts": {"before": BEFORE, "after": after},
        "reviewed_uuids": [
            {**t, "test": f"converts {t['input']}",
             "comment": entries.get(t["uuid"], {}).get("comment")}
            for t in TARGETS
        ],
        "inputs": cases,
        "expected_cases_enabled": expected_count,
        "expected_vs_actual": table,
        "expected_vs_actual_note": actuals_note,
        "coverage_notes": coverage_notes(entries, cases),
        "runner": runs,
        "tool_versions": versions,
        "result": "FAIL" if problems else "PASS",
        "problems": problems,
    }
    (HERE / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"evidence written to {HERE.relative_to(ROOT)}/evidence.json")
    if problems:
        print("\nRESULT: FAIL")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("\nRESULT: PASS")
    return 0


# ----------------------------------------------------------------- self-test

def self_test():
    results = []

    def check(label, condition):
        results.append((label, bool(condition)))

    good = "Tests:       16 passed, 16 total\n"
    check("good run passes", judge_reference(0, good, 16)[0] == [])
    check("ANSI colours are ignored",
          judge_reference(0, "\x1b[32mTests:\x1b[0m       16 passed, 16 total", 16)[0] == [])

    problems, _ = judge_reference(0, "No tests found, exiting with code 0\n", 16)
    check("zero-test run (exit 0, no summary) fails", problems)
    problems, _ = judge_reference(0, "Tests:       0 total\n", 16)
    check("'0 total' fails as a zero-test run", any("zero-test" in p for p in problems))

    problems, _ = judge_reference(255, good, 16)
    check("non-zero child exit fails", any("exited with code 255" in p for p in problems))

    problems, _ = judge_reference(1, "Tests:       2 failed, 14 passed, 16 total\n", 16)
    check("assertion failure fails", any("assertion failure" in p for p in problems))

    problems, _ = judge_reference(0, "Tests:       15 skipped, 1 passed, 16 total\n", 16)
    check("skipped cases fail", any("skipped" in p for p in problems))

    problems, _ = judge_reference(0, "Tests:       15 passed, 15 total\n", 16)
    check("wrong executed count fails", any("expected 16" in p for p in problems))

    check("stub that fails to compile is accepted",
          judge_stub(255, "error TS2554: Expected 0 arguments, but got 1.\n", 16)[0] == [])
    check("stub that passes is rejected", judge_stub(0, good, 16)[0] != [])

    src = (EXERCISE / ".meta" / "config.json").exists() and \
        (EXERCISE / load_config()["test"]).read_text(encoding="utf-8")
    if src:
        enabled = enable_all_cases(src)
        check("enabling leaves no skipped cases", leftover_skips(enabled) == [])
        check("enabling keeps the case count", count_cases(enabled) == len(re.findall(r"\bx?it\(", src)))
        check("unused xit import is removed", "xit" not in enabled)

    for label, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {label}")
    failed = [label for label, ok in results if not ok]
    print(f"\nself-test: {len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else full_check())
