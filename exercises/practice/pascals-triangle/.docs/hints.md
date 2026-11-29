# Hints

## `readonly` in TypeScript

The `Triangle` reference declares `public readonly rows: number[][]` and `public readonly lastRow: number[]`. `readonly` means the _property_ cannot be reassigned after the constructor, so `triangle.rows = []` is a compile error. It does **not** freeze the array stored in it:

```ts
class Pascal {
  public readonly rows: number[][]

  constructor() {
    this.rows = [[1], [1, 1]]
  }
}

const triangle = new Pascal()
triangle.rows.push([1, 2, 1])
console.log(triangle.rows.length)
```

Output: `3`. The push succeeds because `readonly` is shallow and exists only at compile time.

### Pitfall: `lastRow` and `rows` share arrays

The last row is the same array object as the final entry of `rows`. Changing one changes the other, while a copy is independent:

```ts
const rows: number[][] = [[1], [1, 1]]
const aliased = rows[rows.length - 1]
const copied = [...rows[rows.length - 1]]

aliased.push(99)
copied.push(42)

console.log(rows[1])
```

Output: `[ 1, 1, 99 ]`. The alias changed `rows`, and the copy did not. When you build each row from the previous one, create a new array instead of editing the previous row.

Reference: [TypeScript handbook, `readonly`](https://www.typescriptlang.org/docs/handbook/2/classes.html#readonly)