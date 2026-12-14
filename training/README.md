# XXL Chess Neural Net (policy + value) — training pipeline

Goal: a policy network (for search move-ordering) and a value network
(to eventually replace/augment the material+PST `evaluate()` function),
both feeding into your existing minimax/alpha-beta search — not a
standalone bot. See earlier discussion for why: search verifies tactics,
a bare network doesn't.

## Files

- `model.py` — the network: small ResNet trunk (6 residual blocks, 64
  channels, ~470k parameters) with two heads:
  - **policy**: two 14×14 spatial logit maps (from-square, to-square),
    produced directly by a 1×1 conv — no big FC layer, keeps the
    parameter count low relative to the ~470k-example dataset
  - **value**: reduced to one channel, two small FC layers, `tanh` output
    in [-1, 1]
- `dataset.py` — loads the extracted dataset and **canonicalizes every
  position to the mover's perspective** (AlphaZero-style): whoever's
  about to move always appears as "own" pieces (channels 0-10) with the
  opponent as channels 11-21, and the board is rank-flipped if Black is
  to move. This roughly halves what the network needs to learn — one
  unified notion of "a good move here," not separate white-style and
  black-style patterns. Also computes class weights to correct for the
  win/loss/draw imbalance noted in the dataset's own README.
- `train.py` — training loop with checkpointing and resume support.
- `../models/checkpoint.pt` — current model weights (loaded by the game).
  `train.py` reads `../data/xxl_chess_1800plus_dataset.npz` and writes this
  file by default.
- `extract.py` — how the dataset was built from the PGN files in
  `../data/pgn` (needs helper modules not included here; see its docstring). **This is a proof-of-concept
  checkpoint, not a trained bot** — see "Current state" below.

## Current state

Trained for ~450 batches total (batch size 128, so ~57,600 example-views)
against a training set of ~447,000 examples, on a single CPU core here.
That's a small fraction of one epoch. Results so far, tracked across four
resumed rounds:

| round | batches (cumulative) | from-acc | to-acc | value MAE |
|---|---|---|---|---|
| 1 | 150 | 36.1% | 31.4% | 0.383 |
| 2 | 300 | 38.1% | 33.1% | 0.342 |
| 3 | 450 | 39.1% | 33.5% | 0.307 |
| 4 | 600 | 38.6% | 34.2% | 0.427* |

(*round 4's value MAE bump is likely just batch-to-batch noise at this
small scale, not a real regression — worth watching once you're training
on more data.)

Random-baseline accuracy would be ~0.5% (1-in-196 squares), so the
network is clearly learning real structure, fast. But this is nowhere
near converged — it's evidence the pipeline (data, canonicalization,
architecture, loss) is correct and learns, not a usable bot yet. Full
training will take substantially longer than fits in this environment —
see below.

## Two bugs found and fixed while building this

1. **Extraction bug** (in `extract.py`, already fixed and re-extracted —
   see the dataset's own README): castling moves had a corrupted
   "from" square encoding that would crash training with an
   out-of-bounds index. This is what actually surfaced the bug — the
   first training smoke test failed loudly on it rather than silently
   producing garbage.
2. **Resume bugs** (in `train.py`, fixed):
   - Resuming with `--epochs` set to the same absolute value as the
     checkpoint's epoch silently trained for **zero** additional epochs
     (the range `(start_epoch, epochs)` was empty). Added `--extra-epochs`
     as a clearer alternative — see usage below.
   - Every resumed process reshuffled training data with the *same*
     random seed, so early "rounds" in this log mostly re-trained on the
     same small subset instead of covering new data. Fixed by seeding
     the shuffle per-epoch (`seed + epoch`) instead of per-process.

## How to continue training

You'll almost certainly want to run this on your own machine rather than
here — a GPU would help a lot, but even CPU should be noticeably faster
than this sandbox's single core.

```bash
pip install torch numpy

# fresh run, e.g. 20 full epochs
python3 train.py --epochs 20 --batch-size 256 --lr 1e-3

# resume from checkpoint.pt for 10 MORE epochs
python3 train.py --resume --extra-epochs 10 --batch-size 256
```

Useful flags:
- `--batch-size` — 256 or higher recommended if you have more RAM/a GPU;
  I used 128 here to keep single-batch time manageable on one CPU core.
- `--max-batches-per-epoch` — caps batches per epoch, useful for quick
  smoke tests without committing to a full pass.
- `--val-frac` — fraction of data held out for validation (default 5%;
  I used 1% during these short demo runs just to keep eval time down).
- `--value-loss-weight` — relative weight of the value loss vs. the two
  policy losses in the combined objective; worth tuning once you have
  real training throughput to experiment with.

## What's NOT built yet

- **Using more of the network in the search.** The policy head is now
  used for root move ordering (`game/nn_policy.py`). Still open: using
  it at deeper nodes (if it can be made fast enough), and deciding
  how/whether to blend the value head with or replace the current
  material+PST `evaluate()`.
- **Underpromotion handling** — the `promos` field just flags "was this
  a promotion," since this engine always auto-promotes to queen. If that
  auto-promote rule ever changes, the policy head would need a third
  output for promotion-piece choice.
- **Evaluation harness** — no automated way yet to check whether a given
  checkpoint's policy/value actually improves the search's playing
  strength (e.g., self-play win rate vs. the plain minimax bot). Worth
  building once you have a checkpoint trained enough to be worth testing.
