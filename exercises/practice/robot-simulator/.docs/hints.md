# Hints

## General

- Keep track of the robot's current `bearing` (`'north' | 'east' | 'south' | 'west'`) and `coordinates` (`[number, number]`), defaulting to `'north'` and `[0, 0]`.
- Validate the direction passed to `place(...)` and any unrecognized instruction character in `evaluate(...)` by throwing `InvalidInputError`.

## Choosing an Approach

There are two common ways to represent directions and state transitions in TypeScript:

1. **Explicit conditional branching (`if` / `else if` chains + instruction mapping)**:
   Each movement (`turnLeft`, `turnRight`, `advance`) branches explicitly on `this.bearing`, and `evaluate` maps `'L'`, `'R'`, `'A'` to action names before executing them.
   - **When it is clearer**: Every transition (`'north'` -> `'east'`, etc.) is spelled out at the call site, so a reader does not have to remember an implicit array ordering.
   - **Cost**: Repeating 4-way branches across three methods adds boilerplate, and mapping the input string into an intermediate array of instruction strings allocates $O(n)$ extra memory for an instruction string of length $n$.

2. **Ordered cyclic array + step-delta lookup table**:
   Store the four bearings in clockwise order (`['north', 'east', 'south', 'west'] as const`) so turning right is `(idx + 1) % 4` and turning left is `(idx + 3) % 4`, and map each bearing to its `[dx, dy]` unit vector (`north: [0, 1]`, `east: [1, 0]`, `south: [0, -1]`, `west: [-1, 0]`).
   - **When it is clearer**: Turning and advancing become single-line table lookups with no duplicated branching, and iterating over `instructions` with `for (const ch of instructions)` avoids allocating an intermediate array.
   - **Extra memory / work**: Keeps small constant $O(1)$ static lookup tables in memory and performs a cyclic index lookup (`indexOf` + modulo) per turn instead of direct string comparisons.

### Worked Example

Consider the three baseline cases and a short instruction sequence:

- **Default state** (`new Robot()`): `bearing` starts at `'north'` (index `0`) and `coordinates` at `[0, 0]`.
- **Placing the robot** (`robot.place({ direction: 'east', x: 0, y: 0 })` or `direction: 'west'`): validates that `direction` is one of the four bearings and sets `bearing` and `coordinates` (so `'west'` at origin yields `bearing === 'west'` and `coordinates` `[0, 0]`).
- **Stepping `'RA'` from `{0, 0}` facing `'north'`**:
  - `'R'` advances clockwise index `(0 + 1) % 4 = 1` -> `'east'`.
  - `'A'` adds `DELTA['east']` (`[1, 0]`) to `[0, 0]` -> `[1, 0]` facing `'east'`.
