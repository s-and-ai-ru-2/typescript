# ocr-numbers: isolated runner

Exercise directory: `exercises/practice/ocr-numbers/`

## Run it

```bash
python3 tools/course_checks/r47-t049.py
```

The runner copies the exercise (dotfiles included) into a temporary directory, puts the reference named in `.meta/config.json` (`.meta/proof.ci.ts`) in place of the learner stub (`ocr-numbers.ts`) in that copy only, enables every test case, and runs the exercise's own `test` script. The learner files in the working tree are never written to. The temporary directory is removed even when the run fails or is interrupted.

Options:

- `--reference FILE` tests another file instead of the config's example.
- `--select REGEX` only runs cases whose title matches. Everything else is skipped.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | every executed case passed |
| 1 | a case failed, or the child process exited non-zero |
| 2 | usage or environment error (missing reference, `yarn install` failed) |
| 3 | zero cases executed (an empty selection is a failure) |
| 4 | the exercise files changed during the run |
| 130 | interrupted |

The last stdout line is `RESULT {json}` with the declared, selected, executed and passed counts, the status of each case and the tool versions.

## Requirements

- Node matching `engines` in the exercise's `package.json` (`^18.16.0 || >=20.0.0`).
- Corepack, with the Yarn version pinned by `packageManager` (4.5.1). `yarn install` needs network access on the first run.
- Python 3.
- Observed during this coursework: Yarn 4.5.1 crashed with `EBADF` on Node 24.15.0, and worked on Node 26.7.0.

## Verify the runner

```bash
python3 work/R47-T049/check.py
```

It runs the real reference, a deliberately failing reference, an empty selection and an interrupted run, and compares a hash of the exercise directory before and after each one.
