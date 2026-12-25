"""Step 5 (local GPU version of notebooks/train_cnn.ipynb): fine-tune MobileNetV3-Large on the
same three-dataset training list as the LBP models (data/mix.csv, see make_mix.py).

  Training data : features/train_meta.csv  (CelebA-Spoof 25%, NUAA 35%, LCC-FASD 40%; faces found)
  Validation    : 10% of the training PEOPLE/GROUPS (never mixed with training), picks the epoch
                  and the threshold (equal-error point)
  Test          : features/test_meta.csv (same faces as the LBP evaluation) -> outputs/cnn_test_scores.csv
Face crop exactly as for the LBP models (BB box for CelebA, the app's face detector otherwise),
resized to 224x224 RGB, JPEG-normalised (random quality for training, fixed for val/test).
Augmentation (train only): flip, small random resized crop, slight brightness/contrast.
No hue/saturation jitter: colour cues matter for spoof detection.
AdamW lr 1e-4 (wd 1e-4), cosine schedule, batch 64, 8 epochs, mixed precision.

Raw 224x224 crops are cached once in data/cnn_cache/ (git-ignored: derived from dataset images).

Saves: models/cnn_mobilenetv3.pt, models/cnn_threshold.json,
       outputs/cnn_test_scores.csv, outputs/cnn_training_curve.png
Run (GPU environment):  .venv-gpu\\Scripts\\python -u src/train_cnn.py
"""
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, roc_curve
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import v2 as T

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cnn import build_model, face_to_rgb224, jpeg_rgb, normalize
from features import JPEG_QUALITY, JPEG_TRAIN_RANGE, FaceDetector, crop_face, load_dataset_face

ROOT = Path(__file__).resolve().parents[1]
DATA, FEAT, MODELS, OUT = ROOT / "data", ROOT / "features", ROOT / "models", ROOT / "outputs"
CACHE = DATA / "cnn_cache"
SEED = 42
EPOCHS, BATCH, LR, WEIGHT_DECAY = 8, 64, 1e-4, 1e-4
VAL_FRACTION = 0.10
NUM_WORKERS = 2   # Windows: every worker process loads its own copy of torch + CUDA (lots of memory)


def eer_threshold(y, spoof_prob):
    """Threshold on P(spoof) where FAR (spoof accepted as live) = FRR (live rejected)."""
    fpr, tpr, thr = roc_curve(y, spoof_prob)
    far, frr = 1 - tpr, fpr
    i = np.argmin(np.abs(far - frr))
    return float(min(thr[i], 1.0)), float(far[i]), float(frr[i])


_det = None


def get_face(rel_path, dataset):
    """Face crop exactly as in extract_features.py."""
    if dataset == "celeba":
        return load_dataset_face(DATA / rel_path)
    global _det
    if _det is None:
        _det = FaceDetector()
    img = cv2.imread(str(DATA / rel_path))
    box = _det.detect(img)
    return None if box is None else crop_face(img, box)


def cache_crops(df, name):
    """Raw 224x224 RGB crops (no JPEG yet) in a memory-mapped .npy file; built once."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path, paths_file = CACHE / f"{name}_crops.npy", CACHE / f"{name}_paths.csv"
    if path.exists() and paths_file.exists() and pd.read_csv(paths_file).path.tolist() == df.path.tolist():
        print(f"{name}: using cache {np.load(path, mmap_mode='r').shape}")
        return path
    arr = np.lib.format.open_memmap(path, mode="w+", dtype=np.uint8, shape=(len(df), 224, 224, 3))
    rows = list(zip(df.path, df.dataset))

    def work(i):
        face = get_face(*rows[i])   # the detector is not thread-safe -> one thread for NUAA/LCC
        assert face is not None and face.size, rows[i]
        arr[i] = face_to_rgb224(face, jpeg_quality=None)

    t0 = time.time()
    cel = [i for i, (_, d) in enumerate(rows) if d == "celeba"]
    other = [i for i, (_, d) in enumerate(rows) if d != "celeba"]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, cel))
    for i in other:
        work(i)
    arr.flush()
    del arr
    df[["path"]].to_csv(paths_file, index=False)
    print(f"{name}: cached {len(rows)} crops in {time.time() - t0:.0f}s")
    return path


class FaceDataset(Dataset):
    """Opens the memory-mapped crop file lazily in each worker (cheap to send to worker processes)."""

    def __init__(self, crops_path, labels, transform=None, random_jpeg=False):
        self.crops_path, self.labels = crops_path, np.asarray(labels)
        self.transform, self.random_jpeg, self.crops = transform, random_jpeg, None

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        if self.crops is None:
            self.crops = np.load(self.crops_path, mmap_mode="r")
        x = torch.from_numpy(np.array(self.crops[i])).permute(2, 0, 1)   # uint8, 3x224x224
        if self.transform is not None:
            x = self.transform(x)
        q = int(torch.randint(JPEG_TRAIN_RANGE[0], JPEG_TRAIN_RANGE[1] + 1, ())) if self.random_jpeg else JPEG_QUALITY
        x = torch.from_numpy(jpeg_rgb(x.permute(1, 2, 0).numpy(), q)).permute(2, 0, 1)
        return normalize(x), int(self.labels[i])


def main():
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    assert torch.cuda.is_available(), "No GPU found: run this with the GPU environment (.venv-gpu)"
    device = "cuda"
    print("device:", torch.cuda.get_device_name(0), "| torch", torch.__version__)
    torch.backends.cudnn.benchmark = True

    # ---- lists: training people split into train / validation ----
    train_all = pd.read_csv(FEAT / "train_meta.csv")
    test_df = pd.read_csv(FEAT / "test_meta.csv")
    groups = np.array(sorted(train_all.group.unique()))
    val_groups = set(np.random.RandomState(SEED).choice(groups, int(round(len(groups) * VAL_FRACTION)), replace=False))
    is_val = train_all.group.isin(val_groups)
    train_df, val_df = train_all[~is_val].reset_index(drop=True), train_all[is_val].reset_index(drop=True)
    assert not set(train_df.group) & set(val_df.group)
    for name, d in [("train", train_df), ("val", val_df), ("test", test_df)]:
        tab = d.groupby(["dataset", "label"]).size().unstack(fill_value=0)
        print(f"{name:5s}: {len(d):6d} faces ({(d.label == 0).sum()} real, {(d.label == 1).sum()} spoof) | "
              + ", ".join(f"{ds} {r[0]}/{r[1]}" for ds, r in tab.iterrows()))

    # ---- crops (cached once) ----
    train_c, val_c, test_c = (cache_crops(d, n) for d, n in [(train_df, "train"), (val_df, "val"), (test_df, "test")])

    train_tf = T.Compose([
        T.RandomResizedCrop(224, scale=(0.85, 1.0), ratio=(0.9, 1.1), antialias=True),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.15, contrast=0.15),   # no hue / saturation jitter
    ])
    # worker processes only for training; validation/test load in the main process (no extra copies of torch)
    train_loader = DataLoader(FaceDataset(train_c, train_df.label, train_tf, random_jpeg=True), shuffle=True,
                              generator=torch.Generator().manual_seed(SEED), drop_last=True, batch_size=BATCH,
                              num_workers=NUM_WORKERS, pin_memory=True, persistent_workers=True)
    val_loader = DataLoader(FaceDataset(val_c, val_df.label), shuffle=False, batch_size=BATCH, num_workers=0)
    test_loader = DataLoader(FaceDataset(test_c, test_df.label), shuffle=False, batch_size=BATCH, num_workers=0)

    @torch.no_grad()
    def predict(model, loader):
        model.eval()
        out = []
        for x, _ in loader:
            with torch.autocast(device_type="cuda", dtype=torch.float16):
                logits = model(x.to(device, non_blocking=True))
            out.append(torch.softmax(logits.float(), 1)[:, 1].cpu())
        return torch.cat(out).numpy()

    # ---- fine-tune; keep the epoch with the lowest validation HTER ----
    model = build_model(pretrained=True).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS * len(train_loader))
    scaler = torch.amp.GradScaler("cuda")
    criterion = nn.CrossEntropyLoss()
    y_val = val_df.label.values
    history, best_hter = [], float("inf")
    print(f"{len(train_loader)} training batches per epoch", flush=True)
    for epoch in range(1, EPOCHS + 1):
        model.train()
        t0, loss_sum, n = time.time(), 0.0, 0
        for x, y in train_loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda", dtype=torch.float16):
                loss = criterion(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            loss_sum += loss.item() * len(y); n += len(y)

        p_val = predict(model, val_loader)
        thr, far, frr = eer_threshold(y_val, p_val)
        hter = (far + frr) / 2
        acc = float(((p_val >= thr).astype(int) == y_val).mean())
        auc = roc_auc_score(y_val, p_val)
        history.append(dict(epoch=epoch, train_loss=loss_sum / n, val_acc=acc, val_hter=hter, val_auc=auc))
        mark = ""
        if hter < best_hter:
            best_hter, mark = hter, "  <- best, saved"
            torch.save(model.state_dict(), MODELS / "cnn_mobilenetv3.pt")
            (MODELS / "cnn_threshold.json").write_text(json.dumps(dict(
                threshold=thr, best_epoch=epoch, val_hter=hter, val_far=far, val_frr=frr, val_acc=acc, val_auc=auc,
                training_data="data/mix.csv (CelebA-Spoof 25%, NUAA 35%, LCC-FASD 40%)",
                note="predict SPOOF if P(spoof) >= threshold"), indent=2))
        print(f"epoch {epoch}/{EPOCHS}  train loss {loss_sum / n:.4f}  val acc {acc:.4f}  "
              f"val HTER {hter:.4f}  val AUC {auc:.4f}  ({time.time() - t0:.0f}s){mark}", flush=True)

    # ---- training curve ----
    h = pd.DataFrame(history)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    a1.plot(h.epoch, h.train_loss, "o-")
    a1.set(title="Training loss", xlabel="epoch", ylabel="cross-entropy")
    a2.plot(h.epoch, h.val_acc, "o-", label="val accuracy")
    a2.plot(h.epoch, h.val_hter, "o-", label="val HTER")
    a2.axvline(h.loc[h.val_hter.idxmin(), "epoch"], color="gray", ls="--", label="best epoch")
    a2.set(title="Validation", xlabel="epoch")
    a2.legend()
    fig.tight_layout()
    fig.savefig(OUT / "cnn_training_curve.png", dpi=150)
    plt.close(fig)

    # ---- test scores with the best checkpoint (the full comparison is in evaluate.py) ----
    model.load_state_dict(torch.load(MODELS / "cnn_mobilenetv3.pt", map_location=device))
    info = json.loads((MODELS / "cnn_threshold.json").read_text())
    p_test = predict(model, test_loader)
    pd.DataFrame(dict(path=test_df.path, dataset=test_df.dataset, spoof_type=test_df.spoof_type,
                      spoof_probability=p_test)).to_csv(OUT / "cnn_test_scores.csv", index=False)
    print(f"\nbest epoch {info['best_epoch']}, threshold {info['threshold']:.4f} (chosen on validation)")
    for ds, g in test_df.groupby("dataset", sort=False):
        y, p = g.label.values, p_test[g.index]
        pred = (p >= info["threshold"]).astype(int)
        far = ((pred == 0) & (y == 1)).sum() / (y == 1).sum()
        frr = ((pred == 1) & (y == 0)).sum() / (y == 0).sum()
        print(f"TEST {ds:7s}: acc {(pred == y).mean():.4f}  FAR {far:.4f}  FRR {frr:.4f}  "
              f"HTER {(far + frr) / 2:.4f}  AUC {roc_auc_score(y, p):.4f}")
    print("Saved models/cnn_mobilenetv3.pt, models/cnn_threshold.json, outputs/cnn_test_scores.csv, "
          "outputs/cnn_training_curve.png")


if __name__ == "__main__":
    main()
