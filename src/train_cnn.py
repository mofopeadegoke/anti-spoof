"""Step 5, version 7 (local GPU): fine-tune MobileNetV3-Large on ALL the training images of the
three datasets, with balanced sampling and webcam-style augmentation.

  Training pool : every official TRAINING image of CelebA-Spoof (16k), NUAA (people 0001-0010, 8.7k)
                  and LCC-FASD (15k) where a face is found (~40k faces; built with make_mix.py's lists)
  Sampling      : each epoch draws faces with weights so that the datasets count 40% LCC-FASD /
                  35% NUAA / 25% CelebA-Spoof (same shares as data/mix.csv), real = spoof within each
                  dataset, and the 10 CelebA attack types equally. More variety, same balance.
  Validation    : 10% of the training PEOPLE of each dataset (never mixed with training); picks the
                  epoch and the threshold (equal-error point, weighted with the same shares)
  Test          : features/test_meta.csv (same faces as the LBP evaluation) -> outputs/cnn_test_scores.csv
Face crop exactly as for the LBP models (BB box for CelebA, the app's face detector otherwise),
resized to 224x224 RGB, detail-limited (shrunk to 112 px and back, see cnn.DETAIL_SIZE: removes the
"sharp = spoof" shortcut), JPEG-normalised (random quality for training, fixed for val/test).
Augmentation (train only, real AND spoof alike): flip, small random resized crop, slight
brightness/contrast, plus webcam-style effects: low resolution, slight blur, sensor noise,
under/over-exposure (gamma). No hue/saturation jitter: colour cues matter for spoof detection.
AdamW lr 1e-4 (wd 1e-4), cosine schedule, batch 64, 12 epochs x 300 batches, mixed precision.

Raw 224x224 crops are cached once in data/cnn_cache/ (git-ignored: derived from dataset images).
Previous versions: v5 (data/mix.csv only) src/train_cnn_v5_backup.py + models/v5/;
v6 (all data, full detail) src/train_cnn_v6_backup.py + models/v6/.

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
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision.transforms import v2 as T

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cnn import build_model, face_to_rgb224, jpeg_rgb, limit_detail, normalize
from features import JPEG_QUALITY, JPEG_TRAIN_RANGE, FaceDetector, crop_face, load_dataset_face
import make_mix

ROOT = Path(__file__).resolve().parents[1]
DATA, FEAT, MODELS, OUT = ROOT / "data", ROOT / "features", ROOT / "models", ROOT / "outputs"
CACHE = DATA / "cnn_cache"
SEED = 42
EPOCHS, BATCH, LR, WEIGHT_DECAY = 12, 64, 1e-4, 1e-4
BATCHES_PER_EPOCH = 300
SHARE = make_mix.SHARE   # lcc 0.40, nuaa 0.35, celeba 0.25
VAL_FRACTION = 0.10
NUM_WORKERS = 2   # Windows: every worker process loads its own copy of torch + CUDA (lots of memory)


def eer_threshold(y, spoof_prob, weight=None):
    """Threshold on P(spoof) where FAR (spoof accepted as live) = FRR (live rejected)."""
    fpr, tpr, thr = roc_curve(y, spoof_prob, sample_weight=weight)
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


def full_train_list():
    """Every official training image of the three datasets (lists from make_mix.py)."""
    df = pd.concat([make_mix.celeba(), make_mix.nuaa(), make_mix.lcc()], ignore_index=True)
    return df[df.split == "train"].reset_index(drop=True)


def cache_crops(df, name):
    """Raw 224x224 RGB crops (no JPEG yet) in a memory-mapped .npy file; built once.
    Returns (crop file, boolean array: face found)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path, paths_file = CACHE / f"{name}_crops.npy", CACHE / f"{name}_paths.csv"
    if path.exists() and paths_file.exists():
        old = pd.read_csv(paths_file)
        if old.path.tolist() == df.path.tolist():
            found = old.found.values.astype(bool) if "found" in old else np.ones(len(old), bool)
            print(f"{name}: using cache {np.load(path, mmap_mode='r').shape}, {found.sum()} faces found")
            return path, found
    arr = np.lib.format.open_memmap(path, mode="w+", dtype=np.uint8, shape=(len(df), 224, 224, 3))
    rows = list(zip(df.path, df.dataset))
    found = np.zeros(len(rows), bool)

    def work(i):
        face = get_face(*rows[i])   # the detector is not thread-safe -> one thread for NUAA/LCC
        if face is not None and face.size:
            arr[i] = face_to_rgb224(face, jpeg_quality=None, detail=False)
            found[i] = True

    t0 = time.time()
    cel = [i for i, (_, d) in enumerate(rows) if d == "celeba"]
    other = [i for i, (_, d) in enumerate(rows) if d != "celeba"]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, cel))
    for k, i in enumerate(other):
        work(i)
        if k % 2000 == 0:
            print(f"  {name}: face detection {k}/{len(other)} ({time.time() - t0:.0f}s)", flush=True)
    arr.flush()
    del arr
    pd.DataFrame(dict(path=df.path, found=found)).to_csv(paths_file, index=False)
    print(f"{name}: cached {found.sum()} / {len(rows)} faces in {time.time() - t0:.0f}s")
    return path, found


class WebcamLook:
    """Webcam-style effects on a uint8 3xHxW tensor, applied to real AND spoof faces alike, so that
    'looks like a cheap webcam' never tells the model which class a face is."""

    def __call__(self, x):
        x = x.float()
        r = lambda: float(torch.rand(()))
        u = lambda a, b: a + (b - a) * r()
        if r() < 0.3:   # low resolution: shrink, then blow back up
            s = int(x.shape[-1] * u(0.25, 0.5))   # below the 112 px detail limit
            x = F.interpolate(F.interpolate(x[None], size=(s, s), mode="bilinear", antialias=True),
                              size=x.shape[-2:], mode="bilinear", align_corners=False)[0]
        if r() < 0.2:   # slight focus blur
            x = T.functional.gaussian_blur(x, kernel_size=5, sigma=u(0.3, 1.5))
        if r() < 0.3:   # under/over-exposure: gamma 0.6 (brighter) .. 2.2 (darker)
            x = 255.0 * (x.clamp(0, 255) / 255.0) ** float(np.exp(u(np.log(0.6), np.log(2.2))))
        if r() < 0.3:   # sensor noise
            x = x + torch.randn_like(x) * u(2.0, 8.0)
        return x.clamp(0, 255).round().to(torch.uint8)


class FaceDataset(Dataset):
    """Opens the memory-mapped crop file lazily in each worker (cheap to send to worker processes)."""

    def __init__(self, crops_path, labels, transform=None, random_jpeg=False, index=None):
        self.crops_path, self.labels = crops_path, np.asarray(labels)
        self.index = np.arange(len(self.labels)) if index is None else np.asarray(index)
        self.transform, self.random_jpeg, self.crops = transform, random_jpeg, None

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        if self.crops is None:
            self.crops = np.load(self.crops_path, mmap_mode="r")
        # same steps as cnn.face_to_rgb224: limit detail, (augment), JPEG
        x = torch.from_numpy(limit_detail(np.array(self.crops[self.index[i]]))).permute(2, 0, 1)   # uint8 3x224x224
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

    # ---- lists: ALL training images; 10% of each dataset's people -> validation ----
    pool = full_train_list()
    test_df = pd.read_csv(FEAT / "test_meta.csv")
    rng = np.random.RandomState(SEED)
    val_groups = set()
    for ds, d in pool.groupby("dataset"):
        g = np.array(sorted(d.group.unique()))
        val_groups |= set(rng.choice(g, max(1, int(round(len(g) * VAL_FRACTION))), replace=False))
    is_val = pool.group.isin(val_groups)
    train_df, val_df = pool[~is_val].reset_index(drop=True), pool[is_val].reset_index(drop=True)
    assert not set(train_df.group) & set(val_df.group)
    assert not set(train_df.path) & set(test_df.path)

    # ---- crops (cached once); drop images where no face was found ----
    (train_c, tr_found), (val_c, va_found) = cache_crops(train_df, "full_train"), cache_crops(val_df, "full_val")
    test_c, te_found = cache_crops(test_df, "test")
    assert te_found.all()
    train_df, val_df = train_df[tr_found], val_df[va_found]   # keep original row numbers = cache rows
    for name, d in [("train", train_df), ("val", val_df), ("test", test_df)]:
        tab = d.groupby(["dataset", "label"]).size().unstack(fill_value=0)
        print(f"{name:5s}: {len(d):6d} faces ({(d.label == 0).sum()} real, {(d.label == 1).sum()} spoof) | "
              + ", ".join(f"{ds} {r[0]}/{r[1]}" for ds, r in tab.iterrows()))

    def balance_weights(d):
        """Per-face weight: dataset share, real = spoof, CelebA attack types equal."""
        cell = d.dataset + "_" + d.label.astype(str) + np.where(d.dataset == "celeba", "_" + d.spoof_type.astype(str), "")
        n_cells_per_class = cell.groupby([d.dataset, d.label]).transform("nunique")
        return (d.dataset.map(SHARE) * 0.5 / n_cells_per_class / cell.map(cell.value_counts())).values

    train_tf = T.Compose([
        T.RandomResizedCrop(224, scale=(0.85, 1.0), ratio=(0.9, 1.1), antialias=True),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.15, contrast=0.15),   # no hue / saturation jitter
        WebcamLook(),
    ])
    # worker processes only for training; validation/test load in the main process (no extra copies of torch)
    sampler = WeightedRandomSampler(torch.as_tensor(balance_weights(train_df), dtype=torch.double),
                                    num_samples=BATCHES_PER_EPOCH * BATCH, replacement=True,
                                    generator=torch.Generator().manual_seed(SEED))
    train_loader = DataLoader(FaceDataset(train_c, train_df.label, train_tf, random_jpeg=True, index=train_df.index),
                              sampler=sampler, drop_last=True, batch_size=BATCH,
                              num_workers=NUM_WORKERS, pin_memory=True, persistent_workers=True)
    val_loader = DataLoader(FaceDataset(val_c, val_df.label, index=val_df.index), shuffle=False, batch_size=BATCH, num_workers=0)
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
    w_val = balance_weights(val_df)   # same shares as training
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
        thr, far, frr = eer_threshold(y_val, p_val, w_val)
        hter = (far + frr) / 2
        acc = float(np.average((p_val >= thr).astype(int) == y_val, weights=w_val))
        auc = roc_auc_score(y_val, p_val, sample_weight=w_val)
        history.append(dict(epoch=epoch, train_loss=loss_sum / n, val_acc=acc, val_hter=hter, val_auc=auc))
        mark = ""
        if hter < best_hter:
            best_hter, mark = hter, "  <- best, saved"
            torch.save(model.state_dict(), MODELS / "cnn_mobilenetv3.pt")
            (MODELS / "cnn_threshold.json").write_text(json.dumps(dict(
                threshold=thr, best_epoch=epoch, val_hter=hter, val_far=far, val_frr=frr, val_acc=acc, val_auc=auc,
                training_data="all training images of CelebA-Spoof, NUAA, LCC-FASD; sampled 25/35/40%, webcam-style augmentation, detail limited to 112 px",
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
