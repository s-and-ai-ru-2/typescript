class Pascal {
  public readonly rows: number[][]

  constructor() {
    this.rows = [[1], [1, 1]]
  }
}

const triangle = new Pascal()
triangle.rows.push([1, 2, 1])
console.log(triangle.rows.length)