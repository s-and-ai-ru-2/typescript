# Raindrops: canonical-case decisions

Scope: `exercises/practice/raindrops/.meta/tests.toml`.

## Counts

| Moment | Entries | Included | Excluded (`include = false`) |
| ------ | ------- | -------- | ---------------------------- |
| Before | 18      | 18       | 0                            |
| After  | 18      | 18       | 0                            |

This change only adds `comment` keys. No `include` value was touched. The
`comment` key is used (not a `#` comment) because the file header says regular
comments are removed when the file is regenerated, while manually added keys
are kept.

## Mapping for the three reviewed cases

| UUID | Canonical description | Status | Test in `raindrops.test.ts` | Reference behavior (`.meta/proof.ci.ts`) |
| ---- | --------------------- | ------ | --------------------------- | ---------------------------------------- |
| `1575d549-e502-46d4-a8e1-6b7bec6123d8` | the sound for 1 is 1 | included | `converts 1`: `convert(1)` → `'1'` | `1 % 3`, `1 % 5`, `1 % 7` are all `1`, so `converted` stays `''` (falsy) and `drops.toString()` returns `'1'` |
| `1f51a9f9-4895-4539-b182-d7b0a5ab2913` | the sound for 3 is Pling | included | `converts 3`: `convert(3)` → `'Pling'` | `3 % 3 === 0` appends `'Pling'`; `3 % 5` and `3 % 7` are `3`, so nothing else is appended |
| `2d9bfae5-2b21-4bcd-9629-c8c0e388f3e0` | the sound for 5 is Plang | included | `converts 5`: `convert(5)` → `'Plang'` | `5 % 5 === 0` appends `'Plang'`; `5 % 3` is `2` and `5 % 7` is `5`, so nothing else is appended |

None of the three needs an exclusion. They use only the remainder operator
(`%`), strict equality (`===`), string concatenation (`+=`), the falsiness of
`''`, and `Number.prototype.toString()`, all of which TypeScript supports for
small integers. There is no language limitation to document.

## Excluded cases

There are none. Because `tests.toml` has no `include = false` entry, the
distinction between "unsupported behavior" and "replacement case" does not
arise for this exercise. Were an exclusion added later, it should not be
assumed to be a bug: the `comment` should say whether the behavior is
unsupported in TypeScript or replaced by a different test.

## Observed, not changed here

`tests.toml` lists 18 UUIDs but `raindrops.test.ts` has 16 cases.

- In `tests.toml` with no matching test: the "2 to the power 3" case
  (`ce51e0e8-d9d4-446d-9949-96eac4458c2d`), "27 is Pling"
  (`a09c4c58-c662-4e32-97fe-f1501ef7125c`) and "3125 is Plang"
  (`13c6837a-0fcd-4b86-a0eb-20572f7deb0b`).
- In the test file with no entry in `tests.toml`: `converts 12121`.

These were left as they are: include values stay unchanged unless the tests
and their source support the change, and tests are not edited by hand.

## Verify

```
python3 work/R47-T041/check.py
```

The `work/` folder is coursework evidence and must not go into an upstream PR.
