# Maintenance Runner: `isbn-verifier`

## Overview

`tools/course_checks/r47-t039.py` runs the `exercises/practice/isbn-verifier` test suite against the maintained reference (`.meta/proof.ci.ts`) inside an isolated temporary directory so the learner stub (`exercises/practice/isbn-verifier/isbn-verifier.ts`) is never modified.

## Tool Requirements

- **Python 3** (3.9+)
- **Node.js** matching `exercises/practice/isbn-verifier/package.json` (`^18.16.0 || >=20.0.0`)
- **Corepack / Yarn** (`yarn@4.5.1` as pinned in `package.json`, using `common/yarn.lock` for offline/hermetic PnP resolution in the temporary copy)

## Usage

Run against the maintained reference from `.meta/config.json`:

```bash
python3 tools/course_checks/r47-t039.py
```

The runner:
1. Resolves `solution`, `test`, and `example` paths from `exercises/practice/isbn-verifier/.meta/config.json`.
2. Copies the exercise (including dotfiles) into a temporary directory that is automatically cleaned up on exit or failure.
3. Substitutes `.meta/proof.ci.ts` for `isbn-verifier.ts` only inside the temporary copy and enables all `xit`/`xdescribe` cases.
4. Executes `corepack yarn install` and `corepack yarn test` (`test-runner.mjs`: `tsc` + `jest --no-cache --passWithNoTests` with `CI=true`).
5. Exits non-zero if any child command fails, if zero tests execute, or if any test fails.
