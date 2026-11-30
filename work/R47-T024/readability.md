# R47-T024 Readability Improvement (`saddle-points`)

## Concrete Improvement Made
In `exercises/practice/saddle-points/.meta/proof.ci.ts`, the ambiguous loop indices `i` and `j` (which swapped meaning between row and column in the second loop) were replaced with explicit `rowIndex` and `columnIndex` names across all three loops, alongside `rowCount`, `columnCount`, `rowMaxima`, `columnMinima`, `points`, and a one-line comment explaining the 1-based saddle-point invariant.

## Why It Helps Learners
In matrix exercises, reusing `i` for rows in one loop and columns in the next (`matrix[j][i]`) makes it easy to misread indexing order. Naming `rowIndex` and `columnIndex` consistently makes the row-maximum vs. column-minimum invariant immediately clear.

## Interface & Behavior Preserved
The exported `saddlePoints` signature, parameter and return types, 1-based `{ row, column }` result ordering, empty-matrix handling (`[[]]`), and error behavior are completely unchanged.
