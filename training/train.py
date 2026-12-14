"""
train.py -- train the XXL chess policy + value network.

Loads the extracted dataset (default: ../data/xxl_chess_1800plus_dataset.npz),
splits off a validation set, trains XXLChessNet with Adam, and saves a
checkpoint after every epoch (default: ../models/checkpoint.pt, the file
the game loads -- pass --checkpoint to write somewhere else).

Loss = cross-entropy on the from-square + cross-entropy on the to-square
     + value_loss_weight * class-weighted MSE on the game result.

Examples:
    python train.py --epochs 20 --batch-size 256
    python train.py --resume --extra-epochs 10
"""
import sys
import os
import time
import argparse
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

sys.path.insert(0, os.path.dirname(__file__))
from dataset import XXLChessDataset, compute_value_class_weights
from model import XXLChessNet

# default locations, relative to this file (repo layout: training/, data/, models/)
_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.path.join(_HERE, '..', 'data', 'xxl_chess_1800plus_dataset.npz')
DEFAULT_CHECKPOINT = os.path.join(_HERE, '..', 'models', 'checkpoint.pt')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=DEFAULT_DATA)
    ap.add_argument('--epochs', type=int, default=5)
    ap.add_argument('--batch-size', type=int, default=256)
    ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--val-frac', type=float, default=0.05)
    ap.add_argument('--value-loss-weight', type=float, default=1.0)
    ap.add_argument('--checkpoint', default=DEFAULT_CHECKPOINT)
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--extra-epochs', type=int, default=None,
                     help='when resuming, train this many MORE epochs past the '
                          'checkpoint, instead of having to compute the absolute '
                          '--epochs target yourself')
    ap.add_argument('--max-batches-per-epoch', type=int, default=None,
                     help='cap batches per epoch, for quick smoke tests')
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    # ---- train / validation split ----
    raw = np.load(args.data)
    n = len(raw['boards'])
    idx = np.arange(n)
    rng = np.random.default_rng(args.seed)  # train/val split stays fixed across runs
    rng.shuffle(idx)
    n_val = int(n * args.val_frac)
    val_idx, train_idx = idx[:n_val], idx[n_val:]

    train_ds = XXLChessDataset(args.data, indices=train_idx)
    val_ds = XXLChessDataset(args.data, indices=val_idx)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True,
                               num_workers=0, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False,
                             num_workers=0)

    class_weights = compute_value_class_weights(raw['results'][train_idx])
    print('Value class weights (win/draw/loss reweighting):', class_weights)

    # ---- model (optionally resumed from a checkpoint) ----
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print('device:', device)

    model = XXLChessNet().to(device)
    print('model parameters:', model.param_count())

    start_epoch = 0
    if args.resume and os.path.exists(args.checkpoint):
        ckpt = torch.load(args.checkpoint, map_location=device)
        model.load_state_dict(ckpt['model'])
        start_epoch = ckpt['epoch'] + 1
        print(f'resumed from epoch {ckpt["epoch"]}')
        if args.extra_epochs is not None:
            args.epochs = start_epoch + args.extra_epochs

    if start_epoch >= args.epochs:
        print(f'WARNING: start_epoch={start_epoch} >= --epochs={args.epochs}, '
              f'this run will train for ZERO epochs. Use --extra-epochs instead '
              f'of --epochs when resuming, or raise --epochs past the checkpoint.')

    # ---- optimizer and losses ----
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    ce_loss = nn.CrossEntropyLoss()

    def value_loss_fn(pred, target, colors_batch_results):
        # MSE weighted by how rare each result class (loss/draw/win) is
        weights = torch.tensor(
            [class_weights[int(r.item())] for r in colors_batch_results],
            dtype=torch.float32, device=pred.device
        )
        return (weights * (pred - target) ** 2).mean()

    # ---- training loop ----
    for epoch in range(start_epoch, args.epochs):
        torch.manual_seed(args.seed + epoch)  # different shuffle order per epoch,
                                                # including across resumed process restarts
        model.train()
        t0 = time.time()
        total_loss = total_from_loss = total_to_loss = total_value_loss = 0.0
        n_batches = 0
        for i, (boards, froms, tos, values) in enumerate(train_loader):
            if args.max_batches_per_epoch and i >= args.max_batches_per_epoch:
                break
            boards, froms, tos, values = (
                boards.to(device), froms.to(device), tos.to(device), values.to(device)
            )
            optimizer.zero_grad()
            from_logits, to_logits, value_pred = model(boards)
            from_loss = ce_loss(from_logits, froms)
            to_loss = ce_loss(to_logits, tos)
            v_loss = value_loss_fn(value_pred, values, values)
            loss = from_loss + to_loss + args.value_loss_weight * v_loss
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            total_from_loss += from_loss.item()
            total_to_loss += to_loss.item()
            total_value_loss += v_loss.item()
            n_batches += 1

        train_time = time.time() - t0

        # ---- validation: from/to-square accuracy and value error ----
        model.eval()
        val_loss = val_from_correct = val_to_correct = val_n = 0
        val_value_mae = 0.0
        with torch.no_grad():
            for boards, froms, tos, values in val_loader:
                boards, froms, tos, values = (
                    boards.to(device), froms.to(device), tos.to(device), values.to(device)
                )
                from_logits, to_logits, value_pred = model(boards)
                val_from_correct += (from_logits.argmax(1) == froms).sum().item()
                val_to_correct += (to_logits.argmax(1) == tos).sum().item()
                val_value_mae += (value_pred - values).abs().sum().item()
                val_n += boards.size(0)

        print(
            f'epoch {epoch}: batches={n_batches} time={train_time:.1f}s '
            f'| train loss={total_loss/max(n_batches,1):.4f} '
            f'(from={total_from_loss/max(n_batches,1):.4f} '
            f'to={total_to_loss/max(n_batches,1):.4f} '
            f'value={total_value_loss/max(n_batches,1):.4f}) '
            f'| val from-acc={val_from_correct/max(val_n,1):.3f} '
            f'to-acc={val_to_correct/max(val_n,1):.3f} '
            f'value-MAE={val_value_mae/max(val_n,1):.3f}'
        )

        torch.save({'model': model.state_dict(), 'epoch': epoch, 'args': vars(args)},
                   args.checkpoint)

    print('done, checkpoint saved to', args.checkpoint)


if __name__ == '__main__':
    main()
