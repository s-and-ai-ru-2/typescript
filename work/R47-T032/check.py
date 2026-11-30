#!/usr/bin/env python3
"""Assignment entry point for the reusable R47-T032 course check."""

from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "tools" / "course_checks" / "r47-t032.py"
runpy.run_path(str(CHECK), run_name="__main__")
