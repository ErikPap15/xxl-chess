# XXL Chess 1800+ Training Dataset

Extracted from 21,526 real XXL Chess games, taken from 20 PGN files in
`pgn/` (games of 20 top players on Chess.com). Every example is a position
immediately before a move made by a player rated **1800 or higher** at the
time of that game. The filter is applied per mover, not per game, so a strong
player's moves are included even when their opponent was a much lower-rated
(or unrated/placeholder-1500) account.

**471,496 examples**, about 5.5 MB compressed.

## Files

- `xxl_chess_1800plus_dataset.npz` is the dataset itself (schema below).
- `pgn/` holds the source games.
- [`../training/extract.py`](../training/extract.py) is the script that
  produced the dataset. It needs three helper files that are **not in this
  repository**, so it can't be re-run as-is. It is kept as a record of the
  method:
  - `logic_extract.py`, a headless (no pygame) copy of `game/logic.py`, used
    to replay games and generate the position encodings
  - `headless_constants.py`, a no-pygame stand-in for `game/constants.py`
  - `replay_validate.py`, the PGN move parser (handles this dataset's move
    format: `Ce14-f11`, `Qk8xh11+`, `g7-g11=D`, `O-O`, etc.) and the
    game-replay logic that `extract.py` builds on

To use a different rating cutoff, change the `>= 1800` check in
`extract.py`. The script processes a slice of the full game list (all `.pgn`
files sorted and concatenated):

```
python extract.py <start_game_idx> <end_game_idx> <output.npz>
```

Multiple output files can be merged with `np.concatenate` on each array.

## Schema

Six parallel arrays, all the same length (471,496):

| key | dtype | shape | meaning |
|---|---|---|---|
| `boards` | int8 | (N, 196) | board position *before* the move, flattened row-major (`index = row*14 + col`, both 0-indexed) |
| `froms` | int16 | (N,) | source square of the move, same `row*14+col` indexing |
| `tos` | int16 | (N,) | destination square of the move |
| `promos` | int8 | (N,) | 1 if this move was a pawn promotion, else 0 (the game always promotes to a queen, so there is no separate promotion-piece field) |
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

- **Fixed since the first version:** an earlier version of `extract.py` had a
  bug encoding castling moves' "from" square as `king_idx * 196` (a
  piece-list index, not a board square) instead of the king's actual
  square. This produced out-of-range values that crashed training. The
  dataset was fully re-extracted with the correction, and all `froms` and
  `tos` values are now in the valid 0-195 range.

- **Result labels are skewed toward "win".** There are 413,412 win-labeled
  examples against 57,113 loss and only 971 draw, even though raw game
  outcomes (White wins vs Black wins) are close to balanced. Most 1800+
  moves in this dataset come from the 20 players whose files were
  collected, and they mostly beat lower-rated or placeholder-1500
  opponents. A value network trained directly on these labels can pick up an
  "assume I'm winning" bias, and a predictor that always outputs +1 already
  scores a mean absolute error of about 0.24. Use class reweighting or
  balanced sampling, and compare against that baseline.

- **Castling is the 5-square version**, matching the real games' recorded
  `StartFen4` castling squares. I checked this against the FEN metadata and
  by replaying sampled castling moves from the real games. If the live
  game's castling rule is ever changed, this dataset and the game will
  disagree on castling positions.

- **99.98% of move tokens parsed cleanly** (94,937 unique tokens seen, 16
  didn't match the expected pattern, mostly single-letter resign/timeout
  markers rather than real moves). Games are cut off at the first point
  where a token can't be parsed or a move doesn't match the engine's
  legal-move set, so a small number of games contribute fewer plies than
  their full length.

- **Positions from the same game are in the dataset together.** Splitting
  train and validation by position, as `train.py` currently does, lets
  near-duplicate positions appear on both sides.
