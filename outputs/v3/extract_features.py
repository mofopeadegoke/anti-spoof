"""Step 3: crop every face and compute gray + color LBP features, cached to features/.

For each split (train, test) it saves:
  features/<split>_gray.npy   (N, 59)
  features/<split>_color.npy  (N, 354)
  features/<split>_meta.csv   path, subject, label, spoof_type  (same row order as the .npy files)
and, for train only, one lighting-augmented copy of every image (see lighting_augment in features.py):
  features/train_aug_gray.npy, features/train_aug_color.npy  (same row order as train_meta.csv)
If those files already exist, the split is skipped (delete them to recompute).
Uses all CPU cores.

Run:  python src/extract_features.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from features import (JPEG_QUALITY, color_lbp, gray_lbp, load_dataset_face,
                      train_jpeg_qualities)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "celeba" / "CelebA_Spoof"
FEAT = ROOT / "features"


def extract_one(rel_path, jpeg_quality, aug_seed=None):
    face = load_dataset_face(DATA / rel_path)
    if face is None:
        return None
    return gray_lbp(face, jpeg_quality, aug_seed), color_lbp(face, jpeg_quality, aug_seed)


AUG_SEED = 1_000_000  # image i gets lighting seed AUG_SEED + i (reproducible)


def extract_train_aug():
    out_gray, out_color = FEAT / "train_aug_gray.npy", FEAT / "train_aug_color.npy"
    if out_gray.exists() and out_color.exists():
        print(f"[train_aug] cached, skipping: gray {np.load(out_gray).shape}, color {np.load(out_color).shape}")
        return
    meta = pd.read_csv(FEAT / "train_meta.csv", dtype={"subject": str})
    qualities = train_jpeg_qualities(len(meta), seed=43)  # a fresh JPEG quality for the copy
    t0 = time.time()
    results = Parallel(n_jobs=-1, batch_size=64)(
        delayed(extract_one)(p, q, AUG_SEED + i) for i, (p, q) in enumerate(zip(meta.path, qualities)))
    assert all(r is not None for r in results)
    gray = np.stack([r[0] for r in results])
    color = np.stack([r[1] for r in results])
    np.save(out_gray, gray)
    np.save(out_color, color)
    dt = time.time() - t0
    print(f"[train_aug] gray {gray.shape}, color {color.shape}  in {dt:.1f}s")


def main():
    FEAT.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "subset.csv", dtype={"subject": str})

    for split in ["train", "test"]:
        out_gray, out_color = FEAT / f"{split}_gray.npy", FEAT / f"{split}_color.npy"
        out_meta = FEAT / f"{split}_meta.csv"
        if out_gray.exists() and out_color.exists() and out_meta.exists():
            print(f"[{split}] cached, skipping: gray {np.load(out_gray).shape}, color {np.load(out_color).shape}")
            continue

        part = df[df.split == split].reset_index(drop=True)
        # JPEG normalisation: random quality per image for train, fixed quality for test
        if split == "train":
            qualities = train_jpeg_qualities(len(part))
        else:
            qualities = np.full(len(part), JPEG_QUALITY)
        part["jpeg_quality"] = qualities

        t0 = time.time()
        results = Parallel(n_jobs=-1, batch_size=64)(
            delayed(extract_one)(p, q) for p, q in zip(part.path, qualities))
        dt = time.time() - t0

        ok = [r is not None for r in results]
        if not all(ok):
            print(f"[{split}] WARNING: {ok.count(False)} images failed and were dropped")
        part = part[ok].reset_index(drop=True)
        gray = np.stack([r[0] for r in results if r is not None])
        color = np.stack([r[1] for r in results if r is not None])

        np.save(out_gray, gray)
        np.save(out_color, color)
        part.drop(columns="split").to_csv(out_meta, index=False)
        print(f"[{split}] gray {gray.shape}, color {color.shape}  "
              f"in {dt:.1f}s ({dt / len(part) * 1000:.1f} ms per image, all cores)")

    extract_train_aug()


if __name__ == "__main__":
    main()
