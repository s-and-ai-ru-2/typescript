#!/usr/bin/env python3
"""Validate that all file paths in dnd-character/.meta/config.json resolve inside the exercise."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys


def validate_config(config_path: pathlib.Path, exercise_dir: pathlib.Path | None = None) -> dict[str, list[str]]:
    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    ex_dir = (exercise_dir or config_path.parent.parent).resolve()
    data = json.loads(config_path.read_text(encoding="utf-8"))
    files = data.get("files")
    if not isinstance(files, dict):
        raise ValueError("Missing or invalid 'files' object in config.json")

    resolved: dict[str, list[str]] = {}
    for role in ("solution", "test", "example", "editor"):
        entries = files.get(role, [])
        if not isinstance(entries, list):
            raise ValueError(f"Invalid '{role}' entry list in config.json")
        resolved[role] = []
        for rel in entries:
            rel_path = pathlib.Path(rel)
            if rel_path.is_absolute() or ".." in rel_path.parts:
                raise ValueError(f"Outside-exercise or parent-traversal path in '{role}': {rel}")
            target = (ex_dir / rel_path).resolve()
            try:
                target.relative_to(ex_dir)
            except ValueError as exc:
                raise ValueError(f"Path escapes exercise directory in '{role}': {rel}") from exc
            if not target.is_file():
                raise FileNotFoundError(f"Missing {role} file: {rel} (resolved {target})")
            resolved[role].append(str(target.relative_to(ex_dir)))
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    default_cfg = pathlib.Path(__file__).resolve().parents[2] / "exercises" / "practice" / "dnd-character" / ".meta" / "config.json"
    parser.add_argument("--config", type=pathlib.Path, default=default_cfg)
    parser.add_argument("--exercise-dir", type=pathlib.Path, default=None)
    args = parser.parse_args()

    try:
        resolved = validate_config(args.config, args.exercise_dir)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"status": "ok", "resolved": resolved}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
