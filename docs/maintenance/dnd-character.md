# Maintenance Map: `dnd-character`

## File Roles (`exercises/practice/dnd-character/.meta/config.json`)

The exercise configuration declares the maintained file roles in its `files` object:

| Role | Configured Path | Purpose |
| --- | --- | --- |
| `solution` (learner stub) | `exercises/practice/dnd-character/dnd-character.ts` | Unsolved starter stub exported to learners. Must remain unsolved on `main`. |
| `test` | `exercises/practice/dnd-character/dnd-character.test.ts` | Jest test suite (`@jest/globals`), with pending cases marked via `xit`. |
| `example` (reference) | `exercises/practice/dnd-character/.meta/proof.ci.ts` | Maintained reference implementation used by CI and isolated verification. |

## How the Test Runner Finds Files

1. `exercises/practice/dnd-character/package.json` defines `"test": "corepack yarn node test-runner.mjs"`.
2. `exercises/practice/dnd-character/test-runner.mjs` locates `./.meta/config.json` (or `./.exercism/config.json` in a downloaded learner workspace) and reads `custom["flag.tests.jest"]` (`true`) and `custom["flag.tests.tstyche"]` (`false`).
3. It runs `corepack yarn lint:types` (`tsc --noEmit -p .`) using `tsconfig.json`, and then `corepack yarn test:implementation` (`jest --no-cache --passWithNoTests`), which discovers `dnd-character.test.ts` via `jest.config.cjs` and imports `./dnd-character.ts`.
4. During CI or isolated verification, `.meta/proof.ci.ts` is copied over `dnd-character.ts` only inside a temporary copy so the learner stub stays untouched.

## Maintained Sources vs. Generated / Runtime Artifacts

- **Maintained sources**: `.meta/config.json`, `.meta/proof.ci.ts`, `dnd-character.ts`, `dnd-character.test.ts`, `.docs/instructions.md`, `.docs/introduction.md`, `package.json`, `tsconfig.json`, `jest.config.cjs`, `babel.config.cjs`, `eslint.config.mjs`, `test-runner.mjs`.
- **Generated / synced metadata**: `.meta/tests.toml` (synced from `problem-specifications` via `configlet`).
- **Runtime / install artifacts (untracked)**: `.pnp.cjs`, `.pnp.loader.mjs`, `.yarn/`, `coverage/`.

## Reproducible Validation

Validate that every declared path in `files` resolves inside `exercises/practice/dnd-character` and exists on disk:

```bash
python3 tools/course_checks/r47-t038.py
```
