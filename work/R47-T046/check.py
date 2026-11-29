#!/usr/bin/env python3
"""R47-T046: compare the crypto-square reference with an independent alternative.

For each (implementation, mode) pair the exercise is copied (dotfiles included)
into a temporary directory, the implementation is substituted for the learner
stub *in that copy only*, and the exercise's own `test` script is run with
watch mode off.  The working tree is never modified (except for the evidence
files written to work/R47-T046/).

Modes
  enabled  every `xit` is switched on; `it.skip` is left alone (as shipped)
  strict   `it.skip` is switched on too, i.e. literally every case

Exit code is non-zero on any failed assertion.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises/practice/crypto-square"
ALT = HERE / "alt/crypto-square.alt.ts"
CFG = json.loads((EX / ".meta/config.json").read_text())
SOLUTION, TEST, EXAMPLE = (CFG["files"][k][0] for k in ("solution", "test", "example"))
KNOWN_BAD = "54 character plaintext"
NAMED = ["empty plaintext results in an empty ciphertext",
         "normalization results in empty plaintext", "Lowercase"]
failures = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def run(cmd, cwd, **kw):
    env = {**os.environ, "CI": "true", "YARN_ENABLE_IMMUTABLE_INSTALLS": "false",
           "YARN_ENABLE_TELEMETRY": "0"}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, **kw)


def version(cmd, cwd):
    r = run(cmd, cwd)
    return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else "?"


def execute(label, impl, mode):
    with tempfile.TemporaryDirectory(prefix="r47t046-") as tmp:
        work = Path(tmp) / "crypto-square"
        shutil.copytree(EX, work, symlinks=True)          # copies dotfiles
        shutil.copyfile(impl, work / SOLUTION)            # substitute in the copy
        t = work / TEST
        src = t.read_text()
        src = re.sub(r"\bxit\(", "it(", src)
        if mode == "strict":
            src = src.replace("it.skip(", "it(")
        t.write_text(src)
        expected_total = len(re.findall(r"^\s*(?:it|xit|it\.skip)\(", src, re.M))
        expected_run = len(re.findall(r"^\s*it\(", src, re.M))
        inst = run(["corepack", "yarn", "install"], work)
        check(inst.returncode == 0, f"[{label}/{mode}] yarn install exit 0")
        res = run(["corepack", "yarn", "test"], work)       # exercise's own script
        js = work / "jest.json"
        run(["corepack", "yarn", "jest", "--no-cache", "--json", f"--outputFile={js}"], work)
        data = json.loads(js.read_text()) if js.exists() else {}
        cases = [(a["title"], a["status"], a.get("failureMessages", []))
                 for f in data.get("testResults", []) for a in f["assertionResults"]]
        executed = sum(s in ("passed", "failed") for _, s, _ in cases)
        passed = sum(s == "passed" for _, s, _ in cases)
        (HERE / f"log-{label}-{mode}.txt").write_text(res.stdout + res.stderr)
        rec = {"impl": label, "mode": mode, "exit_code": res.returncode,
               "executed": executed, "passed": passed, "declared": expected_total,
               "expected_executed": expected_run,
               "cases": [{"title": a, "status": b} for a, b, _ in cases],
               "failures": {a: [re.sub(r"\x1b\[[0-9;]*m", "", m)[:600] for m in c]
                            for a, b, c in cases if b == "failed"}}
        return rec, cases


def main():
    versions = {"python": sys.version.split()[0], "node": version(["node", "-v"], ROOT),
                "corepack": version(["corepack", "--version"], ROOT)}
    probe = Path(tempfile.mkdtemp(prefix="r47t046-v-")) / "p"
    shutil.copytree(EX, probe)
    run(["corepack", "yarn", "install"], probe)
    for name, cmd in {"yarn": ["corepack", "yarn", "--version"],
                      "jest": ["corepack", "yarn", "jest", "--version"],
                      "typescript": ["corepack", "yarn", "tsc", "--version"]}.items():
        versions[name] = version(cmd, probe)
    shutil.rmtree(probe.parent, ignore_errors=True)

    runs = {}
    for label, impl in (("reference", EX / EXAMPLE), ("alternative", ALT)):
        for mode in ("enabled", "strict"):
            runs[(label, mode)] = execute(label, impl, mode)

    for label in ("reference", "alternative"):
        rec, cases = runs[(label, "enabled")]
        check(rec["executed"] > 0, f"[{label}/enabled] executed {rec['executed']} cases (non-zero)")
        check(rec["exit_code"] == 0, f"[{label}/enabled] child exit code 0 (got {rec['exit_code']})")
        check(rec["executed"] == rec["expected_executed"],
              f"[{label}/enabled] executed {rec['executed']} == expected {rec['expected_executed']}")
        check(rec["passed"] == rec["executed"], f"[{label}/enabled] all executed cases passed")
        status = {t: s for t, s, _ in cases}
        for n in NAMED:
            check(status.get(n) == "passed", f"[{label}/enabled] named case passes: {n}")

    alt, _ = runs[("alternative", "strict")]
    check(alt["exit_code"] == 0 and alt["passed"] == alt["declared"] == 8,
          f"[alternative/strict] all {alt['declared']} declared cases pass (passed {alt['passed']})")
    ref, _ = runs[("reference", "strict")]
    bad = [t for t in ref["failures"]]
    check(len(bad) == 1 and KNOWN_BAD in bad[0],
          "[reference/strict] only known-bad 54-char case fails (upstream keeps it it.skip)")

    # the stub in the working tree must still be unsolved
    stub = (EX / SOLUTION).read_text()
    check("Remove this line and implement the function" in stub, "learner stub is still unsolved")
    check(subprocess.run(["git", "diff", "--quiet", "--", str(EX / SOLUTION), str(EX / TEST)],
                         cwd=ROOT).returncode == 0, "working-tree stub/test files unchanged")

    # inputs / expected vs actual
    src = (EX / TEST).read_text()
    pairs = re.findall(r"(?:x?it(?:\.skip)?)\('([^']+)'.*?new Crypto\(\s*'([^']*)'\s*\).*?toEqual\(\s*'([^']*)'\s*\)",
                       src, re.S)
    ev = {"versions": versions,
          "cases": [{"title": a, "input": b, "expected": c,
                     "reference": next((x["status"] for x in runs[("reference", "strict")][0]["cases"] if x["title"] == a), None),
                     "alternative": next((x["status"] for x in runs[("alternative", "strict")][0]["cases"] if x["title"] == a), None)}
                    for a, b, c in pairs],
          "runs": [r for r, _ in runs.values()], "failed_assertions": failures}
    (HERE / "results.json").write_text(json.dumps(ev, indent=2))
    print(f"\ntool versions: {json.dumps(versions)}")
    print(f"executed (enabled): reference={runs[('reference','enabled')][0]['executed']} "
          f"alternative={runs[('alternative','enabled')][0]['executed']}")
    if failures:
        print(f"\n{len(failures)} assertion(s) failed"); sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
