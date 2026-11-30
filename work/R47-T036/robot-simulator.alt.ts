export class InvalidInputError extends Error {
  constructor(message?: string) {
    super(message || 'Invalid Input')
  }
}

type Direction = 'north' | 'east' | 'south' | 'west'
type Coordinates = [number, number]

const CLOCKWISE_DIRECTIONS: readonly Direction[] = [
  'north',
  'east',
  'south',
  'west',
]

const STEP_DELTAS: Record<Direction, readonly [number, number]> = {
  north: [0, 1],
  east: [1, 0],
  south: [0, -1],
  west: [-1, 0],
}

function isDirection(value: string): value is Direction {
  return (CLOCKWISE_DIRECTIONS as readonly string[]).includes(value)
}

export class Robot {
  private _bearing: Direction = 'north'
  private _coordinates: Coordinates = [0, 0]

  get bearing(): Direction {
    return this._bearing
  }

  get coordinates(): Coordinates {
    return [this._coordinates[0], this._coordinates[1]]
  }

  place({
    x,
    y,
    direction,
  }: {
    x: number
    y: number
    direction: string
  }): void {
    if (!isDirection(direction)) {
      throw new InvalidInputError(`Invalid Robot Bearing: ${direction}`)
    }
    this._bearing = direction
    this._coordinates = [x, y]
  }

  evaluate(instructions: string): void {
    for (const ch of instructions) {
      if (ch === 'R') {
        const idx = CLOCKWISE_DIRECTIONS.indexOf(this._bearing)
        this._bearing = CLOCKWISE_DIRECTIONS[(idx + 1) % 4]
      } else if (ch === 'L') {
        const idx = CLOCKWISE_DIRECTIONS.indexOf(this._bearing)
        this._bearing = CLOCKWISE_DIRECTIONS[(idx + 3) % 4]
      } else if (ch === 'A') {
        const [dx, dy] = STEP_DELTAS[this._bearing]
        this._coordinates = [this._coordinates[0] + dx, this._coordinates[1] + dy]
      } else {
        throw new InvalidInputError(
          `${ch} is not a valid instruction character.`
        )
      }
    }
  }
}
