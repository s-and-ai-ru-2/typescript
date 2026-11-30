# R47-T025 Notes: `queen-attack` Input Sizes & `invalidPosition` Trace

## Domain & Input Size Definition
The chessboard in `exercises/practice/queen-attack/.meta/proof.ci.ts` is fixed at `W = 8`, `H = 8` (64 squares), with 0-indexed coordinates `0 <= row < 8` and `0 <= column < 8`.

Three valid input positions from the exercise domain (with `black` defaulting to `[0, 3]` or explicit `[0, 3]`):
1. **Corner square:** `white = [0, 0]` (`black = [0, 3]`) — minimum valid row and column boundary (`0, 0`).
2. **Center square:** `white = [3, 3]` (`black = [0, 3]`) — interior square away from board edges.
3. **Far edge / corner square:** `white = [7, 7]` (`black = [0, 3]`) — maximum valid row and column boundary (`7, 7`, `H - 1, W - 1`).

## Trace of `invalidPosition` in `.meta/proof.ci.ts`
`invalidPosition({ white, black })` evaluates:
1. `white[0] < 0 || white[0] >= 8 || white[1] < 0 || white[1] >= 8`
2. `black[0] < 0 || black[0] >= 8 || black[1] < 0 || black[1] >= 8`

Operation counts:
- **Corner `[0, 0]` / Center `[3, 3]` / Far edge `[7, 7]` (and named case `queen with a valid position` `[2, 2]`):**
  - 8 scalar comparisons (4 for `white`, 4 for `black`), 2 `if` checks (0 taken), 0 loops -> returns `false`.
- **Named invalid case `queen must have positive row` (`white: [-2, 2]`):**
  - `white[0] < 0` is `true` on the 1st comparison -> short-circuits, 1st `if` branch taken, 0 loops -> returns `true` (throws `'Queen must be placed on the board'`).
- **Named invalid case `queen must have row on board` (`white: [8, 4]`):**
  - `white[0] < 0` is `false`, `white[0] >= 8` is `true` on the 2nd comparison -> short-circuits, 1st `if` branch taken, 0 loops -> returns `true` (throws `'Queen must be placed on the board'`).
