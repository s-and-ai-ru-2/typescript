# Hints

## TypeScript: Union Narrowing

In `findSequence`, the candidate for the next prism hit starts as `let nearest: Prism | undefined` (a union type) because a ray might not hit any prism. Before reading `nearest.id`, `nearest.x`, `nearest.y`, or `nearest.angle`, control-flow analysis narrows `Prism | undefined` to `Prism` using `if (!nearest) break`.

See the [TypeScript Handbook on Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html) for details on truthiness and equality narrowing.

### Micro-example: Narrowing an object union

```ts
type Hit = { id: number; dist: number }

function pickNearest(candidates: Hit[]): number | null {
  let nearest: Hit | undefined
  for (const candidate of candidates) {
    if (!nearest || candidate.dist < nearest.dist) {
      nearest = candidate
    }
  }
  if (!nearest) return null
  return nearest.id
}

console.log(pickNearest([{ id: 1, dist: 10 }, { id: 2, dist: 5 }]))
// Expected output: 2
console.log(pickNearest([]))
// Expected output: null
```

### Contrasting Pitfall: Truthiness narrowing on `number | undefined`

Using `!nearest` is safe for an object union (`Prism | undefined`) because every object is truthy. However, if you track a primitive such as `number | undefined` (for example, a prism `id` or `angle` of `0`), truthiness narrowing treats `0` as falsy:

```ts
function formatHitIdFalsy(hitId: number | undefined): string {
  if (!hitId) return 'none'
  return `hit:${hitId}`
}

function formatHitIdStrict(hitId: number | undefined): string {
  if (hitId === undefined) return 'none'
  return `hit:${hitId}`
}

console.log(formatHitIdFalsy(0))
// Expected output: none
console.log(formatHitIdStrict(0))
// Expected output: hit:0
```

When narrowing `number | undefined`, check `=== undefined` (or `!== undefined`) so valid `0` values are not discarded.
