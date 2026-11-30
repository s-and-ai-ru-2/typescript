#!/usr/bin/env python3
"""Entry point for R47-T022 verification, delegating to tools/course_checks/r47-t022.py."""

from __future__ import annotations

import importlib.util
import pathlib
import sys


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent
MODULE_PATH = REPO_ROOT / "tools" / "course_checks" / "r47-t022.py"


def main() -> int:
    spec = importlib.util.spec_from_file_location("r47_t022", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load check module from {MODULE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run_check(REPO_ROOT, evidence_dir=EVIDENCE_DIR)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL (assertion): {exc}", file=sys.stderr)
        sys.exit(1)
