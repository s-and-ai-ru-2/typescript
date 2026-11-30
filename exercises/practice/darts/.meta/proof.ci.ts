// Time complexity: O(1) — fixed two-coordinate input, fixed arithmetic
// operations, and at most three distance comparisons.
// Auxiliary space complexity: O(1) — fixed number of local variables.

export function score(x: number, y: number): number {
  // Use euclidean distance
  const distanceToDart = Math.sqrt(x * x + y * y)

  // Define points for each section of the target
  if (distanceToDart > 10) {
    return 0
  }

  if (distanceToDart > 5) {
    return 1
  }

  if (distanceToDart > 1) {
    return 5
  }
  return 10
}
