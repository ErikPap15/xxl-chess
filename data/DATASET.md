# XXL Chess 1800+ Training Dataset

Extracted from 21,526 real games across your 20 uploaded PGN files. Every
example is a position immediately before a move made by a player rated
**1800 or higher at the time of that game** — filtered per-mover, not
per-game, so a strong player's moves are included even when their opponent
was a much lower-rated (or unrated/placeholder-1500) account.

**471,496 examples**, ~5.3MB compressed.

## Files

- `xxl_chess_1800plus_dataset.npz` — the dataset itself (see schema below)
- `extract.py` — the extraction script that produced it (re-run this if you
  want to regenerate with a different rating threshold, or once you add
  more games)
- `logic_extract.py` — a headless (no pygame) copy of your chess engine,
  used to replay games and generate the position encodings. This is the
  same engine as your `logic.py`, minus GUI dependencies.
- `headless_constants.py` — no-pygame stand-in for `constants.py`, used by
  `logic_extract.py`
- `replay_validate.py` — the PGN move-notation parser (handles this
  dataset's move format: `Ce14-f11`, `Qk8xh11+`, `g7-g11=D`, `O-O`, etc.)
  and the game-replay logic that `extract.py` builds on

To regenerate the dataset (e.g. after adding more games, or changing the
rating cutoff — edit the `>= 1800` check in `extract.py`), put new `.pgn`
files alongside these scripts and run:
```
python3 extract.py <start_game_idx> <end_game_idx> <output.npz>
```
It processes a slice of the full game list (all `.pgn` files in the same
folder, sorted, concatenated) — this is how the original run was chunked
to stay within execution time limits. Merge multiple output files with
`np.concatenate` on each array if you split the run.

## Schema

Six parallel arrays, all the same length (471,496):

| key | dtype | shape | meaning |
|---|---|---|---|
| `boards` | int8 | (N, 196) | board position *before* the move, flattened row-major (`index = row*14 + col`, both 0-indexed) |
| `froms` | int16 | (N,) | source square of the move, same `row*14+col` indexing |
| `tos` | int16 | (N,) | destination square of the move |
| `promos` | int8 | (N,) | 1 if this move was a pawn promotion, else 0 (this engine always auto-promotes to queen, so no separate promotion-piece field is needed) |
| `colors` | int8 | (N,) | 0 = white made this move, 1 = black made this move |
| `results` | int8 | (N,) | game outcome from the **mover's own perspective**: +1 win, 0 draw, -1 loss |

### Board encoding (`boards`)

Each of the 196 cells is a piece code:
- `0` = empty
- `1`-`11` = white piece, `12`-`22` = black piece (white code + 11)

Code-to-piece mapping (index+1 into this list):
```
['pawn', 'queen', 'king', 'knight', 'rook', 'bishop',
 'amazon', 'archbishop', 'chancellor', 'camel', 'general']
```
So e.g. `9` = white chancellor, `20` = black chancellor (9+11).

### Loading example

```python
import numpy as np

d = np.load('xxl_chess_1800plus_dataset.npz')
boards, froms, tos, promos, colors, results = (
    d['boards'], d['froms'], d['tos'], d['promos'], d['colors'], d['results']
)

# one example, reshaped back to a 14x14 grid
board_grid = boards[0].reshape(14, 14)
```

## Known caveats

- **Fixed since first delivery**: an earlier version of `extract.py` had a
  bug encoding castling moves' "from" square as `king_idx * 196` (a
  piece-list index, not a board square) instead of the king's actual
  square. This produced out-of-range values that would crash training.
  Found via the training pipeline itself failing loudly on it. Fixed,
  and the dataset here has been fully re-extracted from scratch with the
  correction — all `froms`/`tos` values are now verified in the valid
  0-195 range.

- **Result labels are skewed toward "win"**: 413,412 win-labeled examples
  vs. 57,113 loss and only 971 draw, even though raw game outcomes (White
  wins vs Black wins) are close to balanced. This is because most
  1800+-rated moves in this dataset come from the file-owning "top 20"
  players, who mostly beat their (often lower-rated or unrated/
  placeholder-1500) opponents. If you train a value net directly on this,
  it may pick up a "assume I'm winning" bias — worth addressing with
  class reweighting or balanced sampling rather than raw label frequency.

- **This engine plays 5-square castling**, matching the real games'
  recorded `StartFen4` castling squares — confirmed by cross-referencing
  both the FEN metadata and by replaying all sampled castling moves in the
  real games and checking they land where predicted. If you've since
  changed your live-play engine to use a different castling rule (as we
  did briefly during testing, before reverting), note that this dataset
  and that version of the engine would disagree on castling positions —
  this extraction always uses the 5-square version to stay faithful to
  the real recorded games.

- **99.98% of move tokens parsed cleanly** (94,937 unique tokens seen,
  16 didn't match the expected pattern — mostly single-letter
  resign/timeout markers, not real moves). Games are truncated at the
  first point where a token can't be parsed or a move doesn't match the
  engine's legal-move set, so a small number of games may contribute
  fewer plies than their full length.
