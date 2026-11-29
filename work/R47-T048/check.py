#!/usr/bin/env python3
"""R47-T048: validate complex-numbers metadata, test the validator, run the reference."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises/practice/complex-numbers"
TOOL = ROOT / "tools/course_checks/r47-t048.py"
DOC = ROOT / "docs/maintenance/complex-numbers.md"
CFG = json.loads((EX / ".meta/config.json").read_text())
SOLUTION, TEST, EXAMPLE = (CFG["files"][k][0] for k in ("solution", "test", "example"))
NAMED = ["Real part of a purely real number",
         "Real part of a purely imaginary number",
         "Real part of a number with real and imaginary part"]
# (fixture name, role to break, bad path, error line the validator must print)
FIXTURES = [
    ("missing-reference", "example", ".meta/does-not-exist.ts", "missing-file: example"),
    ("missing-test", "test", "does-not-exist.test.ts", "missing-file: test"),
    ("outside-exercise", "solution", "../outside.ts", "outside-exercise: solution"),
]
failures = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def run(cmd, cwd):
    env = {**os.environ, "CI": "true", "YARN_ENABLE_IMMUTABLE_INSTALLS": "false"}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def first_line(r):
    out = (r.stdout or r.stderr).strip().splitlines()
    return out[0] if out else "?"


def validate(exercise_dir):
    r = subprocess.run([sys.executable, str(TOOL), str(exercise_dir)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def main():
    evidence = {"real_config": None, "fixtures": []}

    # 1. the real metadata passes
    rc, out = validate(EX)
    evidence["real_config"] = {"exit": rc, "output": out}
    check(rc == 0, f"real config passes validator (exit {rc}): {out}")

    # 2. each deliberately broken copy fails for exactly the intended reason
    with tempfile.TemporaryDirectory(prefix="r47t048-fx-") as tmp:
        for name, role, bad, want in FIXTURES:
            d = Path(tmp) / name
            shutil.copytree(EX, d, symlinks=True)
            cfg_file = d / ".meta/config.json"
            cfg = json.loads(cfg_file.read_text())
            cfg["files"][role] = [bad]
            cfg_file.write_text(json.dumps(cfg, indent=2))
            rc, out = validate(d)
            lines = out.splitlines()
            evidence["fixtures"].append({"name": name, "input": {role: bad},
                                         "expected": want, "exit": rc, "actual": lines})
            check(rc != 0, f"[{name}] validator exits non-zero (exit {rc})")
            check(len(lines) == 1 and lines[0].startswith(want),
                  f"[{name}] fails only for the intended reason: {want!r} (got {lines})")

    # 3. run the reference through the exercise's own test script, in a temp copy
    versions = {}
    with tempfile.TemporaryDirectory(prefix="r47t048-") as tmp:
        work = Path(tmp) / "complex-numbers"
        shutil.copytree(EX, work, symlinks=True)
        shutil.copyfile(EX / EXAMPLE, work / SOLUTION)
        t = work / TEST
        src = re.sub(r"\bxit\(", "it(", t.read_text())
        t.write_text(src)
        expected = len(re.findall(r"^\s*it\(", src, re.M))
        check(run(["corepack", "yarn", "install"], work).returncode == 0, "yarn install exit 0")
        res = run(["corepack", "yarn", "test"], work)
        js = work / "jest.json"
        run(["corepack", "yarn", "jest", "--no-cache", "--json", f"--outputFile={js}"], work)
        data = json.loads(js.read_text()) if js.exists() else {}
        cases = {a["title"]: a["status"] for f in data.get("testResults", [])
                 for a in f["assertionResults"]}
        executed = sum(s in ("passed", "failed") for s in cases.values())
        passed = sum(s == "passed" for s in cases.values())
        (HERE / "log-reference.txt").write_text(res.stdout + res.stderr)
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
    for n in NAMED:
        check(cases.get(n) == "passed", f"named case passes: {n}")

    # 4. maintenance doc names the real paths
    doc = DOC.read_text() if DOC.exists() else ""
    check(bool(doc), "docs/maintenance/complex-numbers.md exists")
    for p in (SOLUTION, TEST, EXAMPLE):
        check(p in doc, f"doc names the real path {p}")

    # 5. learner stub unsolved and working tree untouched
    stub = (EX / SOLUTION).read_text()
    check("Remove this line and implement the function" in stub, "learner stub is still unsolved")
    check(subprocess.run(["git", "diff", "--quiet", "--", str(EX)], cwd=ROOT).returncode == 0,
          "exercise files in the working tree are unchanged")

    (HERE / "results.json").write_text(json.dumps(
        {"versions": versions, "executed": executed, "passed": passed, "cases": cases,
         "validation": evidence, "failed_assertions": failures}, indent=2))
    print(f"\nversions: {json.dumps(versions)}")
    if failures:
        print(f"\n{len(failures)} assertion(s) failed")
        sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()