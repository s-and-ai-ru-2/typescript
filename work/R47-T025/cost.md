# R47-T025 Cost Statement: `invalidPosition` (`queen-attack`)

## Chosen Valid Inputs (8×8 Fixed Domain)
The `queen-attack` domain is a fixed 8×8 chessboard (`W = 8`, `H = 8`, 64 squares, 0-indexed coordinates `0..7`). Three valid positions spanning the domain are:
1. **Corner:** `white: [0, 0]`, `black: [0, 3]` (lower boundary)
2. **Center:** `white: [3, 3]`, `black: [0, 3]` (interior)
3. **Far edge:** `white: [7, 7]`, `black: [0, 3]` (upper boundary)

## Operation Counts & Fixed Bound
`invalidPosition({ white, black })` performs **zero loops** and never iterates over the 64-square board. For every valid position (`[0, 0]`, `[3, 3]`, `[7, 7]`, and `[2, 2]`), it executes **exactly 8 scalar comparisons** (`< 0` and `>= 8` on each of the 4 coordinates) and **2 `if` checks** (neither branch taken), returning `false`. For invalid positions, short-circuit `||` exits even earlier (1 comparison for `white: [-2, 2]`; 2 comparisons for `white: [8, 4]`).

Because the board dimensions (`8 × 8`) and tuple arity (2 queens × 2 coordinates) are fixed constants, `invalidPosition` has a strict constant bound of **at most 8 comparisons, 2 branches, and 0 loops (`O(1)`)**; asymptotic growth over input size does not apply.

## Timing Measurement Method & Separation of Overhead
- **Correctness first:** All 20 exercise tests (including `queen with a valid position`, `queen must have positive row`, and `queen must have row on board`) are asserted to pass before any timing is collected.
- **Separated from startup/compilation:** Timing is measured inside a single Node.js process after `tsc` compilation and module load, using `process.hrtime.bigint()` across 7 repeated batches of `100,000` calls per position, reporting the median nanoseconds per call in `work/R47-T025/results.json`. Process startup, Yarn/Jest initialization, and TypeScript compilation time are excluded from this micro-measurement.
- **No speedup claimed:** `.meta/proof.ci.ts` is unchanged; no before/after speedup is claimed.
