# Instructions append

## Hints: two ways to read the columns

Take `'Chill out.'`. It normalizes to `chillout` (8 characters), so `c = 3` columns and `r = 3` rows:

```text
c h i
l l o
u t _     <- one empty cell, shown here as _
```

Reading down the columns gives the chunks `clu`, `hlt` and `io ` (the last one padded with a space).

**Approach A: build the rows, then transpose.** Cut the text into rows of `c` characters, collect each column into its own list, then join and re-chunk. It follows the wording of the instructions, so it is easy to match against them. The cost is intermediate rows and columns, and a short last row that you have to handle explicitly.

**Approach B: index arithmetic.** The character at row `i`, column `j` is `text[i * c + j]`. Walk `j` from `0` to `c - 1`, and for each column walk `i` from `0` to `r - 1`. An index that falls past the end of the text becomes a space. No rows or columns are stored, so the padding comes for free, but the formula needs a careful off-by-one check. For the example above, column 2 reads indices `2`, `5` and `8`, and index `8` is out of range, so it becomes the trailing space.

**Trade-off.** Approach A uses extra memory proportional to the message length and several passes over the text. Approach B uses one pass and only the output string. A is clearer when you want to see the rectangle. B is clearer once you trust the formula. Whichever you pick, test the tricky sizes: `''`, `'... --- ...'` (normalizes to nothing), a single character, and a message that does not fill the rectangle.
