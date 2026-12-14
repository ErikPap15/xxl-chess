# XXL Chess

A chess variant on a **14×14 board** with fairy pieces, written in Python with
pygame. Play against a friend, against the computer, or watch the computer
play itself. The AI is an alpha-beta search engine, optionally guided by a
small neural network trained on games from strong human players.

![Screenshot](docs/screenshot.png)

## Features

- Full 14×14 game with 11 piece types, castling, promotion, check and checkmate
- Human vs human, human vs AI, or AI vs AI (toggle each side from the UI)
- Minimax AI with alpha-beta pruning, quiescence search, transposition
  table, killer/history move ordering and futility pruning
- Optional neural-net move ordering (PyTorch), trained on ~470k positions
  from 1800+ rated games
- Board rotation, move highlights, check indicator, captured-pieces panel
- Moves are printed to the console in algebraic notation

## The pieces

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

**Rules that differ from normal chess**

- **Promotion happens in the middle of the board.** A pawn promotes (always to
  a queen) as soon as it crosses the centre line drawn across the board.
- **Castling** moves the king 5 squares toward a rook that hasn't moved; the
  rook lands on the square next to the king.
- There is no en passant.

## Getting started

Requires Python 3.10+.

```bash
git clone <this repo>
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
│   └── extract.py        PGN -> dataset extraction (see note inside)
├── models/checkpoint.pt  trained weights used by the game
├── data/
│   ├── pgn/              games of 20 top XXL chess players (chess.com Variants)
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
   searched first. Better ordering means alpha-beta can prune more.
2. **Search.** Minimax with alpha-beta pruning to depth 4 (set in
   `game/main.py`), with a transposition table, killer moves, a history
   heuristic and futility pruning.
3. **Quiescence search.** At the depth limit, the search keeps following
   captures until the position is quiet, so it doesn't stop in the middle of
   an exchange.
4. **Evaluation.** Material (`PIECE_VALUES` in `constants.py`) plus
   piece-square tables that reward good squares for each piece type
   (`bot.py`).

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

The included checkpoint is an early proof of concept, trained for only a
fraction of an epoch.

## Known limitations

- Stalemate isn't detected during real play. If a side has no legal moves
  but isn't in check, the game doesn't end.
- Pawns always promote to a queen.
- Inside the search, pinned pieces are only checked when the king is
  already in check, which is a deliberate speed trade-off (see
  `get_all_valid_moves_fast` in `bot.py`).
