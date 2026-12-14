# Fairy Chess (14x14, pygame)

A pygame chess variant on a 14x14 board with fairy pieces (amazon,
archbishop, chancellor, camel, general) alongside the standard set.
Supports human vs human, human vs AI, and AI vs AI, with two different
computer opponents (random-move and minimax) plus an optional neural-net
move-ordering assist for the minimax bot.

## File overview

| File | Responsibility |
|---|---|
| `main.py` | Game loop: event handling, turn flow, wiring the AI's chosen move into the board, drawing each frame. |
| `constants.py` | All shared, mutable game state (`constants.white_pieces`, `constants.turn_step`, etc.), board/window sizing, loaded piece images, and tunable AI weights (`PIECE_VALUES`, `MOBILITY_WEIGHT`). Every other file reads/writes state through this module. |
| `logic.py` | **Rules engine.** Legal move generation for every piece type, check/checkmate/pin detection, castling, pawn promotion, capture handling, move execution, algebraic notation printing, and FEN export. Has no knowledge of "which move is best" — it only knows what's *legal*. |
| `bot.py` | **AI opponents.** Position evaluation (material + piece-square tables), the minimax/alpha-beta search bot (`get_minimax_move`) with its supporting fast/cached move generation, the simple random-move bot (`execute_random_move`), and the game-state snapshot/restore helpers the search uses to undo simulated moves. Imports rule-checking primitives from `logic.py`; `logic.py` does not depend on `bot.py`. |
| `nn_policy.py` | Optional neural-net move-ordering hook. Runs one forward pass on the root position to reorder `bot.py`'s candidate moves before minimax runs (better move ordering = more alpha-beta pruning). Fails gracefully to the existing ordering if torch or the checkpoint files aren't present — this is a soft dependency, not a hard requirement. |
| `GUI.py` | All drawing: the board, pieces, move highlights, captured-piece tray, check indicator, promotion menu, rotate button, AI toggle buttons, coordinate labels. |

## What changed in this pass

`logic.py` used to contain both the rules engine *and* the AI opponents in
one 1,665-line file. The AI-related code has been split out into a new
`bot.py`:

**Moved to `bot.py`:**
- `evaluate_material`, `evaluate_mobility`, `evaluate_position`, `evaluate`
- All piece-square tables (`WHITE_PAWN_PST` … `CAMEL_PST`, plus the
  `WHITE_PST`/`BLACK_PST` lookup dicts) and the `make_pst` helper
- `save_game_state`, `restore_game_state`
- `execute_move_sim_fast`, `get_cached_options`, `get_cached_sq_index`,
  `get_all_valid_moves_fast`, `make_move`, `score_move_for_ordering`
- `minimax`, `get_minimax_move` (including the `nn_policy` integration)
- `get_all_valid_moves`, `execute_random_move`
- `execute_move_sim` (an older, unused simulate-a-move helper, kept
  alongside the rest of the AI code it was written to support)

**Stayed in `logic.py`:**
- All `check_<piece>` move generators, `check_options`,
  `square_is_attacked`, `get_attacked_squares`
- `king_in_check`, `remove_pinned_moves`, `check_valid_moves`, `is_checkmate`
- `check_pawn_promotion`, `reset_game`
- `white_notation`, `black_notation`, `generate_fen_direct`
- `handle_piece_selection`, `get_castle_type`, `handle_castling`,
  `track_piece_movement`, `handle_capture`, `execute_move`

This wasn't a purely mechanical move: `execute_move`, `execute_move_sim`,
`reset_game`, and `restore_game_state` each gained a new
`constants.invalidate_move_caches()` call that wasn't there before. This
closes a real gap — the O(1) move-caching system (`options_cache`,
`sq_index_cache`, `attacked_cache`) was only ever being invalidated
*inside* the AI's simulated search (`execute_move_sim_fast`), never for
a real move, a restored snapshot, or a game reset. Since
`get_attacked_squares()` — used by ordinary, non-AI `check_king()` /
`check_options()` calls too, not just the search — trusts those caches
blindly, a stale snapshot left over from deep inside the AI's search
tree could otherwise leak into real gameplay's check/checkmate
detection. Every other change in this pass genuinely is just code
moving from one file to another with no behavior change.

The only other change is `main.py`, which now has an extra `from bot import *` line
so `get_minimax_move` and `evaluate_material` are still in scope.

## Dependency direction

```
main.py ──▶ GUI.py ──▶ logic.py
   │                       ▲
   └────────────────────▶ bot.py ──▶ logic.py
                            │
                            └──▶ nn_policy.py (optional)
```

`logic.py` is the base layer with no dependency on the AI; `bot.py` builds
on top of it; `main.py` and `GUI.py` sit above both.
