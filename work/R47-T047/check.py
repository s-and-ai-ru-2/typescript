#!/usr/bin/env python3
"""R47-T047: run the pascals-triangle reference and assert the hint's micro-examples."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises/practice/pascals-triangle"
CFG = json.loads((EX / ".meta/config.json").read_text())
SOLUTION, TEST, EXAMPLE = (CFG["files"][k][0] for k in ("solution", "test", "example"))
NAMED = ["with one row", "with two rows", "with three rows"]
SNIPPETS = {"example.ts": "3", "pitfall.ts": "[ 1, 1, 99 ]"}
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


def main():
    versions, record = {}, {}
    with tempfile.TemporaryDirectory(prefix="r47t047-") as tmp:
        work = Path(tmp) / "pascals-triangle"
        shutil.copytree(EX, work, symlinks=True)           # includes dotfiles
        shutil.copyfile(EX / EXAMPLE, work / SOLUTION)     # reference only in the copy
        t = work / TEST
        src = re.sub(r"\bxit\(", "it(", t.read_text())     # enable every case
        t.write_text(src)
        expected = len(re.findall(r"^\s*it\(", src, re.M))

        check(run(["corepack", "yarn", "install"], work).returncode == 0, "yarn install exit 0")
        res = run(["corepack", "yarn", "test"], work)      # exercise's own test script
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

    # micro-examples: actual output must equal expected and agree with the hint
    hint = (EX / ".docs/hints.md").read_text()
    blocks = [b.strip() for b in re.findall(r"```ts\n(.*?)```", hint, re.S)]
    outputs = {}
    for name, want in SNIPPETS.items():
        path = HERE / "snippets" / name
        got = run(["node", str(path)], HERE).stdout.strip()
        outputs[name] = {"expected": want, "actual": got}
        check(got == want, f"{name} prints {want!r} (got {got!r})")
        check(path.read_text().strip() in blocks, f"{name} code appears in hints.md")
        check(want in hint, f"hints.md states output {want!r}")

    # construct really exists in the reference
    ref = (EX / EXAMPLE).read_text()
    check("public readonly rows" in ref and "public readonly lastRow" in ref,
          "reference declares readonly rows and lastRow")

    stub = (EX / SOLUTION).read_text()
    check("export class Triangle {}" in stub, "learner stub is still unsolved")
    check(subprocess.run(["git", "diff", "--quiet", "--", str(EX / SOLUTION), str(EX / TEST)],
                         cwd=ROOT).returncode == 0, "working-tree stub/test files unchanged")

    (HERE / "results.json").write_text(json.dumps(
        {"versions": versions, "executed": executed, "passed": passed,
         "cases": cases, "snippets": outputs, "failed_assertions": failures}, indent=2))
    print(f"\nversions: {json.dumps(versions)}")
    if failures:
        print(f"\n{len(failures)} assertion(s) failed")
        sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()