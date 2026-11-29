const rows: number[][] = [[1], [1, 1]]
const aliased = rows[rows.length - 1]
const copied = [...rows[rows.length - 1]]

aliased.push(99)
copied.push(42)

console.log(rows[1])