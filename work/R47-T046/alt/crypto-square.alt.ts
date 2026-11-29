// Alternative approach: never materialise rows or columns.
// Compute the rectangle's shape, then read the normalised text by index
// arithmetic (row * cols + col), walking column by column.
export class Crypto {
  private readonly text: string

  constructor(input: string) {
    this.text = input.toLowerCase().replace(/[^a-z0-9]/g, '')
  }

  get ciphertext(): string {
    const n = this.text.length
    if (n === 0) return ''

    const cols = Math.ceil(Math.sqrt(n))
    const rows = Math.ceil(n / cols)

    const chunks: string[] = []
    for (let col = 0; col < cols; col += 1) {
      let chunk = ''
      for (let row = 0; row < rows; row += 1) {
        const index = row * cols + col
        chunk += index < n ? this.text[index] : ' '
      }
      chunks.push(chunk)
    }
    return chunks.join(' ')
  }
}
