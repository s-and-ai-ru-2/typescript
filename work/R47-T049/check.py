#!/usr/bin/env python3
"""R47-T049: exercise the isolated ocr-numbers runner in four situations."""
import hashlib, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises/practice/ocr-numbers"
TOOL = ROOT / "tools/course_checks/r47-t049.py"
DOC = ROOT / "docs/maintenance/ocr-numbers.md"
CFG = json.loads((EX / ".meta/config.json").read_text())
SOLUTION, TEST, EXAMPLE = (CFG["files"][k][0] for k in ("solution", "test", "example"))
NAMED = ["recognizes zero", "recognizes one", "recognizes two"]
PREFIX = "r47t049-"
failures = []
evidence = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def tree_hash(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            digest.update(str(path.relative_to(root)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def leftovers():
    return {p.name for p in Path(tempfile.gettempdir()).glob(PREFIX + "*")}


def parse_result(out):
    for line in reversed(out.splitlines()):
        if line.startswith("RESULT "):
            return json.loads(line[len("RESULT "):])
    return None


def scenario(name, args, want_exit):
    before, dirs_before = tree_hash(EX), leftovers()
    proc = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True)
    after = tree_hash(EX)
    result = parse_result(proc.stdout)
    evidence.append({"scenario": name, "args": args, "expected_exit": want_exit,
                     "actual_exit": proc.returncode, "result": result,
                     "hash_before": before, "hash_after": after})
    check(proc.returncode == want_exit, f"[{name}] exit {proc.returncode} == expected {want_exit}")
    check(before == after, f"[{name}] exercise hash identical before and after")
    check(leftovers() <= dirs_before, f"[{name}] no temporary directory left behind")
    check(result is not None, f"[{name}] runner printed a RESULT line")
    return result or {}


def main():
    src = (EX / TEST).read_text()
    total = len(re.findall(r"^\s*(?:xit|it\.skip|it)\(", src, re.M))

    # 1. real reference
    r = scenario("real-reference", [], 0)
    check(r.get("executed") == total > 0,
          f"[real-reference] executed {r.get('executed')} == declared {total} (non-zero)")
    check(r.get("passed") == r.get("executed"), "[real-reference] all executed cases passed")
    for n in NAMED:
        check(r.get("cases", {}).get(n) == "passed", f"[real-reference] named case passes: {n}")
    versions = r.get("versions", {})

    # 2. deliberately failing reference
    ref_src = (EX / EXAMPLE).read_text()
    broken = ref_src.replace("return '?'", "return '#'")
    check(broken != ref_src, "failing-reference fixture differs from the real reference")
    with tempfile.TemporaryDirectory(prefix="r47t049-fx-") as tmp:
        bad = Path(tmp) / "broken-reference.ts"
        bad.write_text(broken)
        r = scenario("failing-reference", ["--reference", str(bad)], 1)
    check(0 < r.get("executed", 0) and r.get("passed", 0) < r.get("executed", 0),
          f"[failing-reference] at least one executed case failed ({r.get('passed')}/{r.get('executed')})")

    # 3. empty test selection must fail
    r = scenario("empty-selection", ["--select", "^no such test case$"], 3)
    check(r.get("executed") == 0, "[empty-selection] zero cases executed and reported as such")

    # 4. interrupted run
    before, dirs_before = tree_hash(EX), leftovers()
    proc = subprocess.Popen([sys.executable, str(TOOL)], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=True)
    time.sleep(2)
    os.killpg(proc.pid, signal.SIGINT)
    try:
        proc.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
    time.sleep(2)
    after = tree_hash(EX)
    evidence.append({"scenario": "interrupted", "actual_exit": proc.returncode,
                     "hash_before": before, "hash_after": after})
    check(proc.returncode != 0, f"[interrupted] exit non-zero (got {proc.returncode})")
    check(before == after, "[interrupted] exercise hash identical before and after")
    check(leftovers() <= dirs_before, "[interrupted] no temporary directory left behind")

    # 5. doc, stub, working tree
    doc = DOC.read_text() if DOC.exists() else ""
    check(bool(doc), "docs/maintenance/ocr-numbers.md exists")
    check("tools/course_checks/r47-t049.py" in doc, "doc names the runner command")
    stub = (EX / SOLUTION).read_text()
    check("Remove this line and implement the function" in stub, "learner stub is still unsolved")
    check(subprocess.run(["git", "diff", "--quiet", "--", str(EX)], cwd=ROOT).returncode == 0,
          "exercise files in the working tree are unchanged")

    (HERE / "results.json").write_text(json.dumps(
        {"versions": versions, "declared_cases": total, "scenarios": evidence,
         "failed_assertions": failures}, indent=2))
    print(f"\nversions: {json.dumps(versions)}")
    if failures:
        print(f"\n{len(failures)} assertion(s) failed")
        sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
