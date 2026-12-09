"""PyTorch helpers shared by the two deep-learning methods (Method 2 and Method 3).

Loads the fixed split into memory, applies data augmentation on the GPU, runs the training loop with
model selection on the validation split, and predicts on any split.

Source and AI disclosure: this file was drafted with Claude (Anthropic, model Claude Opus 5.5) and
reviewed by Qiwen Xue. The training loop follows the standard PyTorch pattern from the official
tutorials (https://pytorch.org/tutorials/beginner/basics/optimization_tutorial.html); the choices of
augmentation, optimiser, schedule and model-selection rule are mine and are explained in the notebooks.
"""
import copy
import random
import time

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from common import compute_metrics


def get_device():
    """Apple-silicon GPU (MPS) if present, then CUDA (e.g. Colab), else CPU."""
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_split_tensors(df):
    """Read every image once into uint8 tensors (N, 3, 64, 64). 27,000 images take about 330 MB."""
    out = {}
    for split in ["train", "val", "test"]:
        part = df[df["split"] == split]
        x = np.stack([np.asarray(Image.open(p).convert("RGB")) for p in part["path"]])
        out[split] = (torch.from_numpy(x).permute(0, 3, 1, 2).contiguous(),
                      torch.from_numpy(part["label_id"].to_numpy()).long())
    return out


def augment(x):
    """Random flips and 90-degree rotations, one choice per batch (the 8 symmetries of a square).

    Satellite patches are taken from straight above, so 'up' has no meaning: a rotated or mirrored
    field is still the same field. These transforms add variety without creating unrealistic images.
    """
    if random.random() < 0.5:
        x = x.flip(3)
    k = random.randint(0, 3)
    return torch.rot90(x, k, dims=(2, 3)) if k else x


def prepare(x_uint8, mean, std, size=None):
    """uint8 batch -> normalised float batch on the same device, optionally resized (bilinear)."""
    x = x_uint8.float() / 255.0
    if size is not None and size != x.shape[-1]:
        x = F.interpolate(x, size=(size, size), mode="bilinear", align_corners=False)
    return (x - mean) / std


@torch.no_grad()
def predict(model, x_uint8, mean, std, device, size=None, batch_size=256):
    """Return (predicted labels, softmax probabilities) as numpy arrays."""
    model.eval()
    probs = []
    for i in range(0, len(x_uint8), batch_size):
        xb = prepare(x_uint8[i:i + batch_size].to(device), mean, std, size)
        probs.append(torch.softmax(model(xb), 1).float().cpu())
    probs = torch.cat(probs).numpy()
    return probs.argmax(1), probs


def train(model, data, mean, std, device, epochs, optimizer, scheduler=None, size=None,
          batch_size=128, use_augment=True, label="model"):
    """Train for a fixed number of epochs and keep the weights of the epoch with the best
    validation macro F1 (the test split is never looked at here). Returns (best model, history)."""
    x_tr, y_tr = data["train"]
    x_va, y_va = data["val"]
    best_f1, best_state, history = -1.0, None, []
    for epoch in range(1, epochs + 1):
        model.train()
        t0 = time.time()
        lr = optimizer.param_groups[0]["lr"]  # learning rate used in this epoch
        perm = torch.randperm(len(x_tr))
        total_loss, n = 0.0, 0
        for i in range(0, len(perm), batch_size):
            idx = perm[i:i + batch_size]
            xb = x_tr[idx].to(device)
            yb = y_tr[idx].to(device)
            if use_augment:
                xb = augment(xb)
            loss = F.cross_entropy(model(prepare(xb, mean, std, size)), yb)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(idx)
            n += len(idx)
        if scheduler is not None:
            scheduler.step()
        y_hat, _ = predict(model, x_va, mean, std, device, size)
        val = compute_metrics(y_va.numpy(), y_hat)
        row = {"epoch": epoch, "train_loss": total_loss / n, "val_accuracy": val["accuracy"],
               "val_macro_f1": val["macro_f1"], "lr": lr,
               "seconds": time.time() - t0}
        history.append(row)
        if val["macro_f1"] > best_f1:
            best_f1, best_state = val["macro_f1"], copy.deepcopy(model.state_dict())
        print(f"[{label}] epoch {epoch:2d}  loss {row['train_loss']:.4f}  "
              f"val acc {val['accuracy']:.4f}  val F1 {val['macro_f1']:.4f}  ({row['seconds']:.0f} s)")
    model.load_state_dict(best_state)
    return model, history
