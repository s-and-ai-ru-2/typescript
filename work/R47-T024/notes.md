# R47-T024 Trace Notes: `saddlePoints`

## Named Cases Traced

1. **`Can identify single saddle point`**
   - Input: `[[9, 8, 7], [5, 3, 2], [6, 6, 7]]`
   - `rowMaxima`: `[9, 5, 7]` (max of each row)
   - `columnMinima`: `[5, 3, 2]` (min of each column)
   - Comparison (`rowMaxima[rowIndex] === columnMinima[columnIndex]`):
     - `rowIndex = 1, columnIndex = 0`: `5 === 5` -> `{ row: 2, column: 1 }`
   - Result: `[{ row: 2, column: 1 }]`

2. **`Can identify that empty matrix has no saddle points`**
   - Input: `[[]]`
   - `rowCount = 1`, `columnCount = 0`
   - `rowMaxima`: `[Number.MIN_VALUE]` (inner column loop runs 0 times)
   - `columnMinima`: `[]` (outer column loop runs 0 times)
   - Comparison loop runs `1 * 0 = 0` times -> Result: `[]`

3. **`Can identify lack of saddle points when there are none`**
   - Input: `[[1, 2, 3], [3, 1, 2], [2, 3, 1]]`
   - `rowMaxima`: `[3, 3, 3]`
   - `columnMinima`: `[1, 1, 1]`
   - No `(rowIndex, columnIndex)` has `3 === 1` -> Result: `[]`
