# Archive

Earlier snapshots of the project, kept for reference. They are **not**
maintained. Most still use the old hard-coded Windows path for the piece
images (`PIECE_PATH` in their `constants.py`), so they won't run as-is.
The current version is in [`../game`](../game).

| Folder | What it is |
|---|---|
| `checkpoint1/` | First version: the whole game in a single file (`XXL_chess.py`) |
| `checkpoint2/` | Split into `main` / `logic` / `GUI` / `constants`, plus `test.py` |
| `checkpoint3/` | Rules and AI improvements |
| `checkpoint4/` | Further engine work |
| `checkpoint5/` | First neural-net move-ordering hook (`nn_policy.py`) |
| `checkpoint6/` | AI code split out of `logic.py` into `bot.py` (see its README) |
| `board-class-version/` | Separate experiment: all game state in a `Board` class, plus an early PGN parser (`parse_pgn.py`) for a value-network evaluator |

`checkpoint7`, the newest version, is what's now in `game/`. Its only
difference from `checkpoint6` is the added quiescence search, transposition
table and move-ordering heuristics in `bot.py`.
