export function saddlePoints(
  matrix: number[][]
): Array<{ row: number; column: number }> {
  const rowCount = matrix.length
  const columnCount = matrix[0].length
  const rowMaxima: number[] = []
  const columnMinima: number[] = []

  for (let rowIndex = 0; rowIndex < rowCount; rowIndex++) {
    let rowMax = Number.MIN_VALUE
    for (let columnIndex = 0; columnIndex < columnCount; columnIndex++) {
      rowMax = Math.max(rowMax, matrix[rowIndex][columnIndex])
    }
    rowMaxima.push(rowMax)
  }

  for (let columnIndex = 0; columnIndex < columnCount; columnIndex++) {
    let columnMin = Number.MAX_VALUE
    for (let rowIndex = 0; rowIndex < rowCount; rowIndex++) {
      columnMin = Math.min(columnMin, matrix[rowIndex][columnIndex])
    }
    columnMinima.push(columnMin)
  }

  // A cell is a saddle point iff it equals both its row maximum and its column minimum (1-based coordinates).
  const points: Array<{ row: number; column: number }> = []
  for (let rowIndex = 0; rowIndex < rowMaxima.length; rowIndex++) {
    for (let columnIndex = 0; columnIndex < columnMinima.length; columnIndex++) {
      if (rowMaxima[rowIndex] === columnMinima[columnIndex]) {
        points.push({ row: rowIndex + 1, column: columnIndex + 1 })
      }
    }
  }

  return points
}
