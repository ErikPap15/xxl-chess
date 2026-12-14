# XXL Chess

A chess variant on a **14×14 board** with fairy pieces, written in Python with
pygame. Play against a friend, against the computer, or watch the computer
play itself. The AI is an alpha-beta search engine. Its move ordering can
optionally be guided by a small neural network (a prototype, trained on real
games of strong players).

![Screenshot](docs/screenshot.png)

## Features

- Full 14×14 game with 11 piece types, castling, promotion, check and checkmate
- Human vs human, human vs AI, or AI vs AI (toggle each side from the UI)
- Minimax AI with alpha-beta pruning, quiescence search, a transposition
  table, killer/history move ordering and futility pruning
- Optional neural-net move ordering (PyTorch). The network was trained on a
  dataset of about 471k positions from games of 1800+ rated players, but the
  included checkpoint is only a short prototype run (see
  [Training the network](#training-the-network))
- Board rotation, move highlights, check indicator, captured-pieces panel
- Moves are printed to the console in algebraic notation

## The pieces

This is an implementation of the **XXL Chess** variant that is also played on
Chess.com. The standard pieces are joined by five fairy pieces (in bold).
Chess.com calls the archbishop a *hawk* and the chancellor an *elephant*.

| Piece | Letter | Moves like |
|---|---|---|
| Pawn | – | one square forward (two from the start), captures diagonally |
| Knight | N | (2,1) jump |
| Bishop | B | diagonals |
| Rook | R | ranks and files |
| Queen | Q | rook + bishop |
| King | K | one square any direction, can castle |
| **Amazon** | A | queen + knight |
| **Archbishop** | H | bishop + knight |
| **Chancellor** | E | rook + knight |
| **General** | M | one square any direction + knight |
| **Camel** | C | (3,1) jump, a "long knight" |

Neither side starts with a queen. Queens only appear through promotion.

**Rules that differ from normal chess**

- **Promotion happens in the middle of the board.** A pawn promotes (always to
  a queen) as soon as it crosses the centre line drawn across the board.
- **Castling** moves the king 5 squares toward a rook that hasn't moved; the
  rook lands on the square next to the king.
- There is no en passant.

## Getting started

Requires Python 3.10+.

```bash
git clone https://github.com/ErikPap15/xxl-chess.git
cd xxl-chess
pip install -r requirements.txt
python game/main.py
```

`torch` is optional. Without it the game works the same; the AI just skips
the neural-net move ordering. Install it with `pip install torch` to turn it on.

### Controls

| Action | How |
|---|---|
| Move a piece | click the piece, then click a highlighted square |
| Switch a side between human and AI | **White / Black** buttons in the bottom bar |
| Flip the board | **Rotate Board** button or the `R` key |
| Restart after a game ends | `Enter` |

By default White is human and Black is the AI.

## Project structure

```
xxl-chess/
├── game/                 the playable game
│   ├── main.py           entry point and game loop
│   ├── constants.py      settings, assets and shared game state
│   ├── logic.py          rules engine: legal moves, check, checkmate, castling
│   ├── bot.py            AI: evaluation, minimax search, random-move bot
│   ├── nn_policy.py      optional neural-net move ordering
│   └── GUI.py            all drawing
├── training/             neural-network training pipeline
│   ├── model.py          the network (small ResNet with policy + value heads)
│   ├── dataset.py        dataset loading and perspective normalisation
│   ├── train.py          training script
│   └── extract.py        PGN -> dataset extraction (kept as a record, can't run as-is)
├── models/checkpoint.pt  prototype weights used by the game
├── data/
│   ├── pgn/              games of 20 top XXL Chess players (Chess.com)
│   ├── xxl_chess_1800plus_dataset.npz   extracted training data
│   └── DATASET.md        dataset format
├── assets/pieces/        piece images
├── docs/                 screenshot
└── archive/              earlier versions of the project (see archive/README.md)
```

`logic.py` only knows what is *legal*, and `bot.py` decides what is *good*.
`logic.py` doesn't depend on `bot.py`.

## How the AI works

1. **Root move ordering (optional).** One pass of the neural network scores
   every candidate move in the current position, and the most promising are
   searched first. Better ordering lets alpha-beta prune more. This only
   happens at the root of the search; deeper nodes use cheaper heuristics.
2. **Search.** Minimax with alpha-beta pruning to depth 4 (set in
   `game/main.py`), with a transposition table, killer moves, a history
   heuristic and futility pruning.
3. **Quiescence search.** At the depth limit, the search keeps following
   captures until the position is quiet, so it doesn't stop in the middle of
   an exchange.
4. **Evaluation.** Material (`PIECE_VALUES` in `constants.py`) plus
   piece-square tables that reward good squares for each piece type
   (`bot.py`). The network's value output is not used in play.

## Training the network

See [`training/README.md`](training/README.md) for details. Short version:

```bash
pip install torch numpy
cd training
python train.py --epochs 20 --batch-size 256          # fresh run
python train.py --resume --extra-epochs 10            # continue training
```

By default `train.py` reads `data/xxl_chess_1800plus_dataset.npz` and writes
`models/checkpoint.pt`, which is the file the game loads. Use
`--checkpoint some_other_file.pt` to keep the current weights.

**The included checkpoint is an early proof of concept.** It was trained for
about 600 batches of 128 positions on a CPU, which is roughly a sixth of one
pass through the dataset. On a small validation set it picked the correct
from-square about 39% of the time and the correct to-square about 34% of the
time (random guessing would be around 0.5%). I have not yet measured whether
it makes the bot play better.

## Data and credits

- The training data comes from games of 20 top XXL Chess players on Chess.com.
  Their usernames appear in the PGN file names. If you are one of them and
  want your games removed, please open an issue.
- Piece images: see [assets/pieces/LICENSE.md](assets/pieces/LICENSE.md). They are licensed separately from the code.
- The XXL Chess variant and its rules are from Chess.com. This project is not
  affiliated with Chess.com.

## Known limitations

- Stalemate isn't detected during real play. If a side has no legal moves
  but isn't in check, the game doesn't end.
- Pawns always promote to a queen.
- Inside the search, pinned pieces are only checked when the king is
  already in check, which is a deliberate speed trade-off (see
  `get_all_valid_moves_fast` in `bot.py`).
- The neural network is a prototype. It only affects move ordering at the
  root, and it has not been tested against the plain search bot.
- There are no automated tests yet.
