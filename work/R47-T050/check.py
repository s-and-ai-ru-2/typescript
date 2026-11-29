#!/usr/bin/env python3
"""R47-T050: run the kindergarten-garden reference and verify the hint's decision table."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises/practice/kindergarten-garden"
HINT = EX / ".docs/hints.md"
CFG = json.loads((EX / ".meta/config.json").read_text())
SOLUTION, TEST, EXAMPLE = (CFG["files"][k][0] for k in ("solution", "test", "example"))
# (test title, diagram as written in the test source, student, expected plants)
DECISIONS = [
    ("garden with single student", r"RC\nGG", "Alice", ["radishes", "clover", "grass", "grass"]),
    ("different garden with single student", r"VC\nRC", "Alice", ["violets", "clover", "radishes", "clover"]),
    ("garden with two students", r"VVCG\nVVRC", "Bob", ["clover", "grass", "radishes", "clover"]),
]
PROBE = """import { it } from '@jest/globals'
import { writeFileSync } from 'node:fs'
import { Garden } from './kindergarten-garden.ts'

it('probe', () => {
  const cases: { diagram: string; student: string }[] = JSON.parse(
    process.env.PROBE_CASES as string
  )
  const out = cases.map((c) => ({
    ...c,
    actual: new Garden(c.diagram).plants(c.student),
  }))
  writeFileSync(process.env.PROBE_OUT as string, JSON.stringify(out))
})
"""
failures = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def run(cmd, cwd, extra_env=None):
    env = {**os.environ, "CI": "true", "YARN_ENABLE_IMMUTABLE_INSTALLS": "false", **(extra_env or {})}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def first_line(r):
    out = (r.stdout or r.stderr).strip().splitlines()
    return out[0] if out else "?"


def extract(src, title):
    pattern = (r"x?it\('" + re.escape(title) +
               r"',\s*\(\)\s*=>\s*\{\s*expect\(new Garden\('([^']*)'\)\.plants\('([^']*)'\)\)"
               r"\.toEqual\(\[([^\]]*)\]\)")
    m = re.search(pattern, src, re.S)
    return (m.group(1), m.group(2), re.findall(r"'([a-z]+)'", m.group(3))) if m else None


def main():
    table, versions = [], {}
    with tempfile.TemporaryDirectory(prefix="r47t050-") as tmp:
        work = Path(tmp) / "kindergarten-garden"
        shutil.copytree(EX, work, symlinks=True)           # includes dotfiles
        shutil.copyfile(EX / EXAMPLE, work / SOLUTION)     # reference only in the copy
        t = work / TEST
        src = re.sub(r"\bxit\(", "it(", t.read_text())
        t.write_text(src)
        expected = len(re.findall(r"^\s*it\(", src, re.M))

        check(run(["corepack", "yarn", "install"], work).returncode == 0, "yarn install exit 0")
        res = run(["corepack", "yarn", "test"], work)       # exercise's own test script
        js = work / "jest.json"
        run(["corepack", "yarn", "jest", "--no-cache", "--json", f"--outputFile={js}"], work)
        data = json.loads(js.read_text()) if js.exists() else {}
        cases = {a["title"]: a["status"] for f in data.get("testResults", [])
                 for a in f["assertionResults"]}
        executed = sum(s in ("passed", "failed") for s in cases.values())
        passed = sum(s == "passed" for s in cases.values())
        (HERE / "log-reference.txt").write_text(res.stdout + res.stderr)

        # probe: ask the reference for the three selected inputs (after the counted run)
        probe_in = [{"diagram": d.replace("\\n", "\n"), "student": s} for _, d, s, _ in DECISIONS]
        out_file = Path(tmp) / "probe.json"
        (work / "probe.test.ts").write_text(PROBE)
        probe = run(["corepack", "yarn", "jest", "--no-cache", "probe.test.ts"], work,
                    {"PROBE_CASES": json.dumps(probe_in), "PROBE_OUT": str(out_file)})
        actual = json.loads(out_file.read_text()) if out_file.exists() else []
        check(probe.returncode == 0 and len(actual) == len(DECISIONS), "probe ran against the reference")

        versions = {"python": sys.version.split()[0],
                    "node": first_line(run(["node", "-v"], ROOT)),
                    "corepack": first_line(run(["corepack", "--version"], ROOT)),
                    "yarn": first_line(run(["corepack", "yarn", "--version"], work)),
                    "jest": first_line(run(["corepack", "yarn", "jest", "--version"], work)),
                    "typescript": first_line(run(["corepack", "yarn", "tsc", "--version"], work))}

    check(executed > 0, f"executed {executed} cases (non-zero)")
    check(res.returncode == 0, f"child exit code 0 (got {res.returncode})")
    check(executed == expected, f"executed {executed} == expected {expected}")
    check(passed == executed, f"all executed cases passed ({passed}/{executed})")

    original = (EX / TEST).read_text()
    hint = HINT.read_text() if HINT.exists() else ""
    check(bool(hint), "exercises/practice/kindergarten-garden/.docs/hints.md exists")
    for i, (title, diagram, student, want) in enumerate(DECISIONS):
        check(cases.get(title) == "passed", f"named case passes against the reference: {title}")
        found = extract(original, title)
        check(found == (diagram, student, want),
              f"[{title}] input and expected result match the test file ({found})")
        got = actual[i]["actual"] if i < len(actual) else None
        check(got == want, f"[{title}] reference output {got} == expected {want}")
        check(f"`{diagram}`" in hint and f"`{student}`" in hint,
              f"[{title}] hint table shows the exact diagram and student")
        check(f"`{', '.join(want)}`" in hint, f"[{title}] hint table shows the exact result")
        table.append({"title": title, "diagram": diagram, "student": student,
                      "expected": want, "actual": got})

    check("## Not specified by the exercise" in hint, "hint states what the exercise leaves unspecified")
    check(not re.search(r"\b(throw|throws|exception)\b", hint, re.I),
          "hint imposes no exception rule")
    stub = (EX / SOLUTION).read_text()
    check("Remove this line and implement the function" in stub, "learner stub is still unsolved")
    check(subprocess.run(["git", "diff", "--quiet", "--", str(EX / SOLUTION), str(EX / TEST)],
                         cwd=ROOT).returncode == 0, "working-tree stub/test files unchanged")

    (HERE / "results.json").write_text(json.dumps(
        {"versions": versions, "executed": executed, "passed": passed, "cases": cases,
         "decision_table": table, "failed_assertions": failures}, indent=2))
    print(f"\nversions: {json.dumps(versions)}")
    if failures:
        print(f"\n{len(failures)} assertion(s) failed")
        sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
