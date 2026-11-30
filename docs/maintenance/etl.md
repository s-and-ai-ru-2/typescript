# `etl` Mutation-Driven Regression & Maintenance Notes

## Contract Mapping (`exercises/practice/etl/etl.test.ts`)

| `tests.toml` UUID | `tests.toml` Description | `etl.test.ts` Test Name | Input | Expected Output |
| --- | --- | --- | --- | --- |
| `78a7a9f9-4490-4a47-8ee9-5a38bb47d28f` | `single letter` | `transforms one value` | `{ 1: ['A'] }` | `{ a: 1 }` |
| `60dbd000-451d-44c7-bdbb-97c73ac1f497` | `single score with multiple letters` | `transforms more values` | `{ 1: ['A', 'E', 'I', 'O', 'U'] }` | `{ a: 1, e: 1, i: 1, o: 1, u: 1 }` |
| `f5c5de0c-301f-4fdd-a0e5-df97d4214f54` | `multiple scores with multiple letters` | `transforms more keys` | `{ 1: ['A', 'E'], 2: ['D', 'G'] }` | `{ a: 1, e: 1, d: 2, g: 2 }` |
| `5db8ea89-ecb4-4dcd-902f-2b418cc87b9d` | `multiple scores with differing numbers of letters` | `transforms a full dataset` | Full 26-letter score map | Full 26-letter lowercase score map |

## Documented Mutant

In a scratch copy of `exercises/practice/etl/.meta/proof.ci.ts`, omit `.toLowerCase()` when assigning the output key:

```diff
--- a/exercises/practice/etl/.meta/proof.ci.ts
+++ b/exercises/practice/etl/.meta/proof.ci.ts
@@ -7,7 +7,7 @@ export function transform(input: { [key: string]: string[] }): {
     if (Object.prototype.hasOwnProperty.call(input, key)) {
       const value = input[key]
       for (const each of value) {
-        phase1[each.toLowerCase()] = Number.parseInt(key, 10)
+        phase1[each] = Number.parseInt(key, 10)
       }
     }
   }
```

- **Why this is a behavioural change:** Instead of normalizing uppercase input letters to lowercase output keys, `transform({ 1: ['A'] })` returns `{ A: 1 }` rather than `{ a: 1 }`.
- **Rejecting test:** `transforms one value` (`tests.toml` UUID `78a7a9f9-4490-4a47-8ee9-5a38bb47d28f`).
- **Reduced input & failing assertion:** `{ 1: ['A'] }` (already the smallest non-empty input allowed by the specification) fails `expect(transform(old)).toEqual(expected)` with `Expected: {"a": 1}` vs `Received: {"A": 1}`.
- **Proposed new case:** None needed — the existing test suite already rejects this mutant.
