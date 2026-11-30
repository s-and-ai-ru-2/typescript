# `line-up` Canonical Case Maintenance Notes

Review of `exercises/practice/line-up/.meta/tests.toml` (19 canonical case entries, 0 exclusions).

## Inclusion Counts

| Metric | Before | After |
| --- | ---: | ---: |
| Total canonical cases | 19 | 19 |
| Included (`include != false`) | 19 | 19 |
| Excluded (`include = false`) | 0 | 0 |

## Selected UUID Mapping & Rationale

| UUID | Canonical Description / Test Name | Status | Input & Expected Output | TypeScript Reference Behavior (`.meta/proof.ci.ts`) |
| --- | --- | --- | --- | --- |
| `7760d1b8-4864-4db4-953b-0fa7c047dbc0` | `format smallest non-exceptional ordinal numeral 4` | Included (`it` in `line-up.test.ts`) | `format('Gianna', 4)` → `'Gianna, you are the 4th customer we serve today. Thank you!'` | `4 % 100 === 4` (not `11..13`) and `4 % 10 === 4` (not `1`, `2`, `3`), so `getSuffix(4)` returns `'th'` and the template literal formats the sentence. |
| `e8b7c715-6baa-4f7b-8fb3-2fa48044ab7a` | `format greatest single digit non-exceptional ordinal numeral 9` | Included (`xit` in `line-up.test.ts`) | `format('Maarten', 9)` → `'Maarten, you are the 9th customer we serve today. Thank you!'` | `9 % 100 === 9` (not `11..13`) and `9 % 10 === 9` (not `1`, `2`, `3`), so `getSuffix(9)` returns `'th'` and the template literal formats the sentence. |
| `f370aae9-7ae7-4247-90ce-e8ff8c6934df` | `format non-exceptional ordinal numeral 5` | Included (`xit` in `line-up.test.ts`) | `format('Petronila', 5)` → `'Petronila, you are the 5th customer we serve today. Thank you!'` | `5 % 100 === 5` (not `11..13`) and `5 % 10 === 5` (not `1`, `2`, `3`), so `getSuffix(5)` returns `'th'` and the template literal formats the sentence. |

All three cases are included in `.meta/tests.toml` with no exclusions and no `include` overrides needed.
