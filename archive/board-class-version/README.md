# XXL Chess NN Evaluator

## Setup
```
pip install torch numpy
```

## Step 1 — Parse PGN files into training data
Put all your .pgn files in the same folder as parse_pgn.py, then run:
```
python parse_pgn.py
```
This creates:
- `positions.npy` — board tensors, shape (N, 22, 14, 14)
- `results.npy`   — game results, shape (N,)

## Step 2 — Train the network
```
python train.py
```
This creates `xxl_eval.pt` — the trained model weights.
Training takes ~30 min on CPU, ~5 min on GPU.

Watch for:
- Val loss decreasing = network is learning
- Val loss increasing while train loss decreases = overfitting (increase dropout)
- Accuracy above 60% = network has learned something meaningful
- Accuracy above 70% = good, ready to integrate

## Step 3 — Integrate into board.py
Add to the top of board.py:
```python
from nn_eval import NNEvaluator
nn = NNEvaluator('xxl_eval.pt')
```

Replace the evaluate() method in the Board class:
```python
def evaluate(self):
    if 'king' not in self.white_pieces:
        return -1000000
    if 'king' not in self.black_pieces:
        return 1000000
    return nn.evaluate(self)
```

## Piece-to-channel mapping
Channel  0: white pawn
Channel  1: white knight
Channel  2: white bishop
Channel  3: white rook
Channel  4: white queen
Channel  5: white king
Channel  6: white amazon
Channel  7: white general
Channel  8: white chancellor (E piece)
Channel  9: white chancellor2 (C piece)
Channel 10: white minister (M piece)
Channel 11-21: same for black

## Tips
- If accuracy is below 55% after 10 epochs, the network isn't learning — 
  check that parse_pgn.py is correctly encoding positions
- If training is very slow, reduce batch_size in train.py
- GPU training is ~6x faster — if you have an Nvidia GPU, CUDA will be used automatically
