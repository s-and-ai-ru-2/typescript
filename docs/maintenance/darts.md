# Darts: Computational Cost Analysis

## 1. Input Domain

The Darts exercise calculates the score for one dart toss.

The input consists of exactly two real-number coordinates:

- `x`: horizontal coordinate
- `y`: vertical coordinate

The input size is fixed at two coordinates. There is no variable-length input such as an array, string, or collection of dart throws.

Therefore, this exercise has a fixed input size.

The analysis assumes TypeScript's fixed-size `number` values and the usual constant-time arithmetic cost model.

## 2. Operations Performed

The reference implementation calculates:

```typescript
const distanceToDart = Math.sqrt(x * x + y * y)
```

It then checks the distance against three boundaries: 10, 5, and 1.

| Operation | Number of operations |
|---|---:|
| Multiplication (`x * x`, `y * y`) | 2 |
| Addition | 1 |
| Square root | 1 |
| Distance comparisons | 1 to 3 |
| Return statement | 1 |

The number of comparisons depends on the branch taken.

## 3. Branch Analysis

| Condition | Comparisons executed | Result |
|---|---:|---:|
| Distance > 10 | 1 | 0 |
| Distance > 5 | 2 | 1 |
| Distance > 1 | 3 | 5 |
| Distance <= 1 | 3 | 10 |

Every execution performs the same distance calculation. Only the number of comparisons changes.

## 4. Time Complexity

The function performs a fixed number of arithmetic operations and at most three comparisons.

There are no loops, recursive calls, or operations whose count grows with input size.

Therefore:

**Time Complexity: O(1)**

## 5. Auxiliary Space Complexity

The function uses a fixed number of local variables and does not allocate memory based on input size.

Therefore:

**Auxiliary Space Complexity: O(1)**

## 6. Validation

The checker in `work/R47-T035/check.py`:

- Copies the exercise into a temporary directory, including hidden files.
- Substitutes the maintained reference implementation only in the temporary copy.
- Enables all disabled exercise tests in that copy.
- Installs the exercise dependencies.
- Runs the exercise's package test script.
- Checks the child process return code and test count.
- Saves input cases, expected results, Python reference-calculated results, test output, and tool versions.

The checker successfully executed all 13 exercise tests:

**Result: 13 passed, 13 total.**

## 7. Conclusion

The Darts scoring function has a fixed-size input consisting of two coordinates. Its operation count is bounded independently of the coordinate values.

The function therefore has constant time complexity, O(1), and constant auxiliary space complexity, O(1).
