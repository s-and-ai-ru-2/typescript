# Hints

## Walkthrough of the first three cases

Each child gets two cups in each row. The child at position `i` in the alphabetical class list (counting from 0) owns the cups at columns `2i` and `2i + 1` of both rows. Rows are separated by a newline character in the diagram string, and the result lists the row nearest the window first: `[row 1 left, row 1 right, row 2 left, row 2 right]`.

The letters stand for `G` grass, `C` clover, `R` radishes and `V` violets. Note the plurals `radishes` and `violets` in the expected output.

| Test case | Diagram | Student | Position | Columns | Row 1 cups | Row 2 cups | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| garden with single student | `RC\nGG` | `Alice` | 0 | 0, 1 | `R`, `C` | `G`, `G` | `radishes, clover, grass, grass` |
| different garden with single student | `VC\nRC` | `Alice` | 0 | 0, 1 | `V`, `C` | `R`, `C` | `violets, clover, radishes, clover` |
| garden with two students | `VVCG\nVVRC` | `Bob` | 1 | 2, 3 | `C`, `G` | `R`, `C` | `clover, grass, radishes, clover` |

In the third case the diagram has two children's worth of cups, so Bob skips Alice's columns 0 and 1 and reads columns 2 and 3 of each row. The first two cases show the same position (Alice) with different letters, so the only thing that changes the result is what is planted in those cups.

## TypeScript representation

- `new Garden(diagram)` takes the diagram as one `string`, and `plants(student)` takes the student's name as a `string`.
- `plants` returns `Plants`, which is `Plant[]`. `Plant` is a union of the four string literals `'grass' | 'clover' | 'radishes' | 'violets'`, derived from an object declared with `as const`. See the [handbook on literal types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#literal-types).
- The tests compare with `toEqual([...])`, so the order of the four plants matters: row 1 first, then row 2, each left to right.

## Not specified by the exercise

The instructions and the three cases above do not say what should happen for:

- a diagram containing letters other than `G`, `C`, `R` and `V`
- rows of unequal length, or an empty diagram
- a student whose name is not in the class
- a student whose cups are beyond the end of the diagram
- whether the list of students you are given is left untouched or reordered

You may handle these however you like. No error handling is specified, and the tests for these three cases do not exercise any of it. Later tests give the class a custom list of students, and the alphabetical rule above applies to that list as well.
