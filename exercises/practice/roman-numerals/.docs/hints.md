# Hints

## Contract Walkthrough & Decision Table

`toRoman(number: number): string` converts a positive integer (`1` through `3999`) into its traditional Roman numeral representation.

In TypeScript, a greedy descending lookup table (`Array<{ arabic: number; roman: string }>`, ordered from `1000` down to `1` and including subtractive pairs such as `900 -> 'CM'`, `4 -> 'IV'`) repeatedly subtracts the largest matching value and appends its numeral. Descending order is required only so larger values and subtractive pairs (`4`, `9`, `40`, `90`, `400`, `900`) are matched before smaller ones (`1`, `5`, `10`, `50`, `100`, `500`).

### Selected Cases (`converts 1`, `converts 2`, `converts 3`)

| Test Case | Input (`number`) | Greedy Trace | Expected Output (`string`) |
| --- | --- | --- | --- |
| `converts 1` | `1` | `1 >= 1` once (`1 - 1 = 0`) | `'I'` |
| `converts 2` | `2` | `1 >= 1` twice (`2 - 1 - 1 = 0`) | `'II'` |
| `converts 3` | `3` | `1 >= 1` three times (`3 - 1 - 1 - 1 = 0`) | `'III'` |

Notice that `1`, `2`, and `3` repeat `'I'` up to three times; starting at `4`, the subtractive entry `{ arabic: 4, roman: 'IV' }` takes precedence so `'IIII'` is never produced.

### Specified vs. Unspecified Inputs

- **Specified**: Positive integers from `1` (`'I'`) up to `3999` (`'MMMCMXCIX'`).
- **Unspecified (outside the exercise contract)**: The specification and test suite do not test or require any exception, clamping, or type coercion for `0`, negative numbers, non-integer numbers, or values above `3999`.
