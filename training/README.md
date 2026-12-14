# Training the neural network

This folder has everything I used to train a small neural network on real
XXL Chess games. The idea isn't to replace the minimax bot with a network.
The network helps the search by suggesting which moves to look at first,
and the search still does the actual calculating. A network on its own
misses tactics, and the search catches them.

## What's in here

- `model.py` is the network itself. It's a small ResNet (6 residual blocks,
  64 channels, about 470k parameters) with two outputs:
  - a **policy head** that predicts which square the move starts from and
    which square it goes to (two 14x14 maps)
  - a **value head** that predicts who is winning, as a number between -1
    and 1 (not used by the game yet)
- `dataset.py` loads the training data. Every position is flipped so it is
  always seen from the side that is about to move. This way the network
  only has to learn one idea of what a good move looks like, instead of
  separate ones for White and Black. It also weights the value loss by how
  rare each result is (win, draw, loss), because most positions in the data
  come from won games.
- `train.py` is the training loop. It saves a checkpoint after every epoch
  and can resume from one.
- `extract.py` is the script I used to turn the PGN files in `../data/pgn`
  into the dataset. It needs three helper files that aren't in this repo
  (`logic_extract.py`, `headless_constants.py`, `replay_validate.py`) and
  reads from a hard-coded folder, so it won't run as-is. It is kept as a
  record of how the data was made. The finished dataset is in `../data/`.

By default `train.py` reads `../data/xxl_chess_1800plus_dataset.npz` and
saves to `../models/checkpoint.pt`, which is the file the game loads.

## The data

The dataset has **471,496 examples**: positions immediately before a move
made by a player rated 1800 or higher, taken from 21,526 games. See
[`../data/DATASET.md`](../data/DATASET.md) for the format and known caveats.

`train.py` holds out part of the data for validation (`--val-frac`, default
5%). With the default that leaves 447,922 training positions and 23,574
validation positions.

## How far I got

The checkpoint in `models/` is only an early test. I trained it for about
600 batches of 128 positions on a CPU. That is roughly 77,000 positions, or
about a sixth of one pass through the data. For these short runs I used a 1%
validation split (4,714 positions), so the numbers below are rough. Results
after each round:

| Round | Batches so far | From-square accuracy | To-square accuracy | Value error (MAE) |
|---|---|---|---|---|
| 1 | 150 | 36.1% | 31.4% | 0.383 |
| 2 | 300 | 38.1% | 33.1% | 0.342 |
| 3 | 450 | 39.1% | 33.5% | 0.307 |
| 4 | 600 | 38.6% | 34.2% | 0.427 |

Accuracy here means the network's top choice for the from-square (or the
to-square) matched the move the player actually made, scored separately for
each square. Guessing uniformly would give about 0.5% (1 in 196 squares), so
the network is clearly picking up real patterns even this early. That chance
level is only a rough reference, since many squares are never a legal
source or target in a given position.

**How to read these numbers**

- **The value head has not learned anything useful yet.** The value labels
  are heavily skewed: 87.7% of examples are wins, 12.1% are losses and 0.2%
  are draws. A predictor that always answers "+1" would score a value error
  of about 0.24 on this data. The network's 0.31 to 0.43 is worse than that,
  so these runs show the value head is not better than a trivial guess. (The
  error is measured on the raw labels, while training uses class weights.)
  The jump in round 4 is probably noise from training on so little data.
- **The accuracy numbers may be a little optimistic.** The validation set is
  chosen by position, not by game, so positions from the same game can end up
  in both training and validation.
- **I haven't measured whether the network helps the bot play better.**
  The main point of these runs was to check that the whole pipeline works
  (data, model, training). It isn't a finished bot yet, and it needs a lot
  more training time, ideally on a GPU.

## Bugs I ran into

1. **Castling moves were saved wrong in the dataset.** The "from" square
   for castling was encoded incorrectly, which crashed training with an
   index error. Luckily it failed loudly in the first test run instead of
   quietly training on bad data. I fixed it in `extract.py` and rebuilt the
   dataset.
2. **Resuming training didn't work properly.**
   - If you resumed with the same `--epochs` value as the checkpoint, it
     trained for zero epochs without saying anything. I added a warning and
     an `--extra-epochs` option so you can just say how many more you want.
   - Every resumed run shuffled the data in the same order, so the first
     rounds kept training on the same small chunk. Now the shuffle changes
     every epoch.

## Training it yourself

```bash
pip install torch numpy

# start from scratch, for example 20 epochs
python train.py --epochs 20 --batch-size 256 --lr 1e-3

# continue from the saved checkpoint for 10 more epochs
python train.py --resume --extra-epochs 10 --batch-size 256
```

Training writes over `models/checkpoint.pt`. If you want to keep the current
weights, add `--checkpoint my_run.pt`.

Useful options:
- `--batch-size`: 256 or more if you have enough memory or a GPU. I used
  128 to keep things manageable on a CPU.
- `--max-batches-per-epoch`: stops each epoch early. Handy for a quick test.
- `--val-frac`: how much of the data to keep aside for validation (default
  5%). I used 1% in the short test runs.
- `--value-loss-weight`: how much the value prediction counts compared to
  the move predictions. Worth experimenting with once training runs longer.

## Ideas for later

- **Measure if it actually helps.** I don't have an automatic way yet to
  test whether a checkpoint makes the bot play better. Two options: compare
  how many positions the search visits at a fixed depth with and without the
  network, and let the bot with the network play many games against the plain
  minimax bot.
- **Split validation by game** instead of by position, so the accuracy
  numbers are not inflated by near-duplicate positions.
- **Fix the value head.** Rebalance or resample the labels, then check the
  value error against the "always +1" baseline before trusting it. After
  that it could be mixed into, or replace, the current evaluation function.
- **Use the network more in the search.** Right now it only orders the
  moves at the very first level (`game/nn_policy.py`). It could be used
  deeper if it can be made fast enough.
- **Promotion choice.** The game always promotes to a queen, so the network
  doesn't predict which piece to promote to. If that rule changes, the
  model will need an extra output for it.
