# Hints

## General

- The input maps each numeric score (stored as an object key string at runtime) to an array of **uppercase** letter strings, whereas the output must map each **lowercase** letter string to its numeric score (`number`).
- Remember both parts of the transformation:
  1. **Lowercase the letter key** (`letter.toLowerCase()`), rather than using the raw uppercase string as the output key.
  2. **Parse the score key to a number** (e.g., `Number(score)` or `Number.parseInt(score, 10)`), since `for...in` / `Object.keys` yields string keys.
- Small diagnostic input to check your implementation:
  - Input: `{ 1: ['A'] }`
  - Expected output: `{ a: 1 }` (not `{ A: 1 }` and not `{ a: '1' }`)
