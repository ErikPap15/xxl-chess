# Training the neural network

This folder has everything I used to train a small neural network on real
XXL chess games. The idea isn't to replace the minimax bot with a network.
The network helps the search by suggesting which moves to look at first,
and the search still does the actual calculating. A network on its own
misses tactics, and the search catches them.

## What's in here

- `model.py` is the network itself. It's a small ResNet (6 residual blocks,
  64 channels, about 470k parameters) with two outputs:
  - a **policy head** that predicts which square the move starts from and
    which square it goes to (two 14x14 maps)
  - a **value head** that predicts who is winning, as a number between -1
    and 1
- `dataset.py` loads the training data. Every position is flipped so it is
  always seen from the side that is about to move. This way the network
  only has to learn one idea of what a good move looks like, instead of
  separate ones for White and Black. It also gives more weight to draws
  and losses, because most positions in the data come from won games.
- `train.py` is the training loop. It saves a checkpoint after every epoch
  and can resume from one.
- `extract.py` is the script I used to turn the PGN files in `../data/pgn`
  into the dataset. It needs a few helper files that aren't in this repo,
  so it won't run as-is, but it shows how the data was made.

By default `train.py` reads `../data/xxl_chess_1800plus_dataset.npz` and
saves to `../models/checkpoint.pt`, which is the file the game loads.

## How far I got

The checkpoint in `models/` is only an early test. I trained it for about
600 batches of 128 positions on a CPU, which is a small part of one pass
through the roughly 447,000 training positions. Results after each round:

| Round | Batches so far | From-square accuracy | To-square accuracy | Value error (MAE) |
|---|---|---|---|---|
| 1 | 150 | 36.1% | 31.4% | 0.383 |
| 2 | 300 | 38.1% | 33.1% | 0.342 |
| 3 | 450 | 39.1% | 33.5% | 0.307 |
| 4 | 600 | 38.6% | 34.2% | 0.427 |

Guessing at random would give about 0.5% (1 in 196 squares), so the network
is clearly picking up real patterns even this early. The jump in value
error in round 4 is probably just noise from training on so little data.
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

- **Use the network more in the search.** Right now it only orders the
  moves at the very first level (`game/nn_policy.py`). It could be used
  deeper if it can be made fast enough. The value head could also be mixed
  into, or replace, the current evaluation function.
- **Promotion choice.** The game always promotes to a queen, so the network
  doesn't predict which piece to promote to. If that rule changes, the
  model will need an extra output for it.
- **Measure if it actually helps.** I don't have an automatic way yet to
  test whether a checkpoint makes the bot play better, for example by
  letting the bot with the network play many games against the plain
  minimax bot.
