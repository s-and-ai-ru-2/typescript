# Accumulate: test-source and runner audit

## Finding

The requested route from `exercises/practice/accumulate/.meta/tests.toml` to
`accumulate.test.ts` does not exist in the checked repository snapshot:
`.meta/tests.toml` is absent. The same absence was confirmed in the upstream
repository and in the fork's `main` branch. No canonical test UUIDs are
therefore available to map, and none are invented here.

The test cases are maintained directly in
`exercises/practice/accumulate/accumulate.test.ts`. There is no per-exercise
Jinja template or test-generation command for this file.

## Actual source and execution path

`exercises/practice/accumulate/.meta/config.json` identifies the files:

| Role | Configured path |
| --- | --- |
| Learner solution | `accumulate.ts` |
| Test source | `accumulate.test.ts` |
| Reference implementation | `.meta/proof.ci.ts` |

The repository's root test runner, `scripts/test.mjs`, delegates preparation
to `scripts/helpers.mjs`. For the selected exercise, `helpers.prepare()`:

1. Reads the paths from `.meta/config.json`.
2. Copies the maintained test file into `tmp_exercises`.
3. Enables intentionally skipped `xit(...)` cases in that temporary copy.
4. Copies `.meta/proof.ci.ts` to the configured solution filename in the
   temporary test directory.
5. Runs the configured test command against that temporary directory.

The root `scripts/sync.mjs` is not a test generator: it synchronizes shared
editor/tooling files and exercise package metadata. The exercise-local
`test-runner.mjs` runs TypeScript compilation and Jest; it does not generate
or rewrite `accumulate.test.ts`.

## Three anchor cases

| Maintained test case | Input | Expected result |
| --- | --- | --- |
| `accumulation empty` | `[]`, square callback | `[]` |
| `accumulate squares` | `[1, 2, 3]`, square callback | `[1, 4, 9]` |
| `accumulate upcases` | `["hello", "world"]`, uppercase callback | `["HELLO", "WORLD"]` |

The first case is enabled in the source with `it`; the latter two are
intentionally marked `xit` for student-facing runs. The track's root test
runner enables them only in its temporary copy. The file also contains the
reversed-strings and recursive-accumulation cases; the focused check enables
and executes those too.

## Reproduction commands

From the repository root, the canonical track command runs the reference
implementation against all configured cases:

```bash
ASSIGNMENT=practice/accumulate corepack yarn test
```

The focused isolated check added for this task is:

```bash
python3 work/R47-T032/check.py
```

It resolves solution, test, and example paths from `.meta/config.json`, copies
the exercise (including dotfiles) into two fresh temporary directories,
substitutes the reference implementation only in those copies, enables all
`xit` cases, installs the exercise dependencies, and runs the exercise
package's `test` script with CI mode enabled (Jest watch mode disabled).

Because the test file is maintained source rather than generated output,
there is no generation timestamp to normalize. The two prepared test files
must compare byte-for-byte. Any difference is reported as a failure. The
check also requires a nonzero test count, the expected number of executed
cases, zero skipped cases, and successful child-process exit codes.

The check writes its inputs, expected/actual test counts, tool versions,
installation logs, and test output under `work/R47-T032/`. Those runtime
evidence files are produced only when the check is actually run; no passing
result is claimed by this documentation.
