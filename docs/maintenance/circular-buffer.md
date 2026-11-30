# `circular-buffer` Test Route & Maintenance Notes

## Generator & CI Entry Points

The Exercism TypeScript track does **not** use a per-exercise Jinja template or automated `.test.ts` generator:

- **Hand-maintained test file:** `exercises/practice/circular-buffer/circular-buffer.test.ts` is maintained by hand.
- **Hand-maintained reference & stub:** `exercises/practice/circular-buffer/.meta/proof.ci.ts` (reference implementation) and `exercises/practice/circular-buffer/circular-buffer.ts` (learner stub) are maintained by hand.
- **Configlet-synced canonical metadata:** `exercises/practice/circular-buffer/.meta/tests.toml` is generated/synced from `exercism/problem-specifications` via `configlet sync` (see `bin/fetch-configlet` and `.github/workflows/run-configlet-sync.yml`).
- **Track config sync script:** `scripts/sync.mjs` (`ASSIGNMENT=practice/circular-buffer corepack yarn sync`) copies shared exercise configuration files (`.vscode/extensions.json`, `.vscode/settings.json`, `.yarnrc.yml`, `babel.config.cjs`, `eslint.config.mjs`, `jest.config.cjs`, `package.json`, `tsconfig.json`). It does not generate `circular-buffer.test.ts`.
- **CI / Exercise test runner:** `scripts/ci.mjs` (`corepack yarn ci`) and `exercises/practice/circular-buffer/test-runner.mjs` (`corepack yarn test`, configured in `exercises/practice/circular-buffer/package.json`) run `tsc --noEmit` and `jest --no-cache --passWithNoTests`.

## Input Files

- Canonical case metadata: `exercises/practice/circular-buffer/.meta/tests.toml`
- Exercise metadata & paths: `exercises/practice/circular-buffer/.meta/config.json`
- Maintained test suite: `exercises/practice/circular-buffer/circular-buffer.test.ts`
- Reference implementation: `exercises/practice/circular-buffer/.meta/proof.ci.ts`
- Exercise instructions: `exercises/practice/circular-buffer/.docs/instructions.md`

## Route from `.meta/tests.toml` to `circular-buffer.test.ts`

Because `circular-buffer.test.ts` is hand-maintained, two fresh temporary copies yield byte-identical `circular-buffer.test.ts` files (0 differences, no generated timestamp header). The three anchored cases map from `.meta/tests.toml` to `circular-buffer.test.ts` as follows:

| Canonical UUID(s) in `.meta/tests.toml` | Canonical Description(s) | Test Name in `circular-buffer.test.ts` | Status in Working Tree | Reference Behavior (`.meta/proof.ci.ts`) |
| --- | --- | --- | --- | --- |
| `28268ed4-4ff3-45f3-820e-895b44d53dfa` | `reading empty buffer should fail` | `reading an empty buffer throws a BufferEmptyError` | `it(...)` (enabled) | `new CircularBuffer<string>(1).read()` checks `this.buffer.length === 0` and throws `new BufferEmptyError()`. |
| `2e6db04a-58a1-425d-ade8-ac30b5f318f3`, `90741fe8-a448-45ce-be2b-de009a24c144` | `can read an item just written`, `each item may only be read once` | `write and read back one item` | `xit(...)` (unlocked when all cases enabled) | `write('1')` pushes `'1'`; first `read()` shifts `'1'`; second `read()` sees `length === 0` and throws `BufferEmptyError`. |
| `be0e62d5-da9c-47a8-b037-5db21827baa7`, `90741fe8-a448-45ce-be2b-de009a24c144` | `items are read in the order they are written`, `each item may only be read once` | `write and read back multiple items` | `xit(...)` (unlocked when all cases enabled) | `write('1')`, `write('2')` push in FIFO order; `read()` shifts `'1'`, then `'2'`; third `read()` throws `BufferEmptyError`. |

## Reproducing & Verifying

Run the automated check (which copies the exercise into an isolated temporary directory, substitutes `.meta/proof.ci.ts`, enables all 10 cases, runs `corepack yarn test` with watch mode disabled, and compares two fresh temporary copies):

```bash
python3 work/R47-T022/check.py
```

Reusable check module: `tools/course_checks/r47-t022.py`.
