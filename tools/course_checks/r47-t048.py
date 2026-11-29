#!/usr/bin/env python3
"""Validate an exercise's .meta/config.json `files` object (R47-T048).

Usage: r47-t048.py <exercise_dir>
Exit 0 when every declared file resolves inside the exercise and exists.
Exit 1 and print one `error-code: detail` line per problem otherwise.
"""
import json
import sys
from pathlib import Path

REQUIRED_ROLES = ("solution", "test", "example")


def validate(exercise_dir):
    ex = Path(exercise_dir).resolve()
    config = json.loads((ex / ".meta/config.json").read_text())
    files = config.get("files")
    if not isinstance(files, dict):
        return ["bad-files-object: 'files' is missing or not an object"]

    errors = []
    for role in REQUIRED_ROLES:
        if not files.get(role):
            errors.append(f"missing-role: {role}")

    for role, paths in files.items():
        if not isinstance(paths, list):
            errors.append(f"bad-role: {role} is not a list")
            continue
        for rel in paths:
            target = (ex / rel).resolve()
            if Path(rel).is_absolute() or ".." in Path(rel).parts or not target.is_relative_to(ex):
                errors.append(f"outside-exercise: {role}: {rel}")
            elif not target.is_file():
                errors.append(f"missing-file: {role}: {rel}")
    return errors


def main():
    if len(sys.argv) != 2:
        print("usage: r47-t048.py <exercise_dir>")
        sys.exit(2)
    errors = validate(sys.argv[1])
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print("OK: every declared file resolves inside the exercise and exists")


if __name__ == "__main__":
    main()