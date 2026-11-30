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

function formatHitIdFalsy(hitId: number | undefined): string {
  if (!hitId) return 'none'
  return `hit:${hitId}`
}

function formatHitIdStrict(hitId: number | undefined): string {
  if (hitId === undefined) return 'none'
  return `hit:${hitId}`
}

console.log(
  JSON.stringify({
    pickNearestHit: pickNearest([
      { id: 1, dist: 10 },
      { id: 2, dist: 5 },
    ]),
    pickNearestEmpty: pickNearest([]),
    pitfallFalsyZero: formatHitIdFalsy(0),
    strictZero: formatHitIdStrict(0),
  })
)
