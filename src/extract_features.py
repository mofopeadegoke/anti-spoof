"""Step 3: crop every face in data/mix.csv and compute its features, cached to features/.

Face crop: CelebA-Spoof uses its own BB box files; NUAA and LCC-FASD have no boxes, so the same
face detector as the app is used (images where no face is found are dropped and counted).

For each split (train, test) it saves:
  features/<split>_gray_lbp.npy   (N, 118)   gray LBP, radius 1 + 2
  features/<split>_color_lbp.npy  (N, 708)   color LBP (Y Cr Cb H S V), radius 1 + 2
  features/<split>_color_lpq.npy  (N, 1536)  color LPQ (Y Cr Cb H S V)
  features/<split>_meta.csv       path, dataset, group, label, spoof_type, jpeg_quality (same row order)
JPEG normalisation: a random quality per image for train, the fixed JPEG_QUALITY for test.
If the files already exist, the split is skipped (delete them to recompute). Uses all CPU cores.

Run:  python src/extract_features.py
"""
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from features import JPEG_QUALITY, FaceDetector, all_features, crop_face, load_dataset_face, train_jpeg_qualities

ROOT = Path(__file__).resolve().parents[1]
DATA, FEAT = ROOT / "data", ROOT / "features"
KINDS = ["gray_lbp", "color_lbp", "color_lpq"]

_detector = None


def get_face(rel_path, dataset):
    """Face crop (BGR) of one image, or None."""
    if dataset == "celeba":
        return load_dataset_face(DATA / rel_path)
    global _detector
    if _detector is None:              # one detector per worker process
        _detector = FaceDetector()
    img = cv2.imread(str(DATA / rel_path))
    if img is None:
        return None
    box = _detector.detect(img)
    return None if box is None else crop_face(img, box)


def extract_one(rel_path, dataset, jpeg_quality):
    face = get_face(rel_path, dataset)
    if face is None or face.size == 0:
        return None
    return all_features(face, jpeg_quality)


def main():
    FEAT.mkdir(exist_ok=True)
    mix = pd.read_csv(DATA / "mix.csv")
    for split in ["train", "test"]:
        outs = {k: FEAT / f"{split}_{k}.npy" for k in KINDS}
        out_meta = FEAT / f"{split}_meta.csv"
        if all(p.exists() for p in outs.values()) and out_meta.exists():
            print(f"[{split}] cached, skipping: " + ", ".join(f"{k} {np.load(p).shape}" for k, p in outs.items()))
            continue

        part = mix[mix.split == split].reset_index(drop=True)
        part["jpeg_quality"] = train_jpeg_qualities(len(part)) if split == "train" else JPEG_QUALITY

        t0 = time.time()
        results = Parallel(n_jobs=-1, batch_size=32)(
            delayed(extract_one)(p, d, q) for p, d, q in zip(part.path, part.dataset, part.jpeg_quality))
        dt = time.time() - t0

        ok = np.array([r is not None for r in results])
        for (ds, lab), g in part[~ok].groupby(["dataset", "label"]):
            print(f"[{split}] no face found, dropped: {len(g)} {ds} {'spoof' if lab else 'real'}")
        part = part[ok].reset_index(drop=True)
        kept = [r for r in results if r is not None]
        for k in KINDS:
            np.save(outs[k], np.stack([r[k] for r in kept]))
        part.drop(columns="split").to_csv(out_meta, index=False)

        print(f"[{split}] {len(part)} faces in {dt:.0f}s ({dt / len(part) * 1000:.1f} ms per image, all cores): "
              + ", ".join(f"{k} {np.load(p).shape}" for k, p in outs.items()))
        tab = part.groupby(["dataset", "label"]).size().unstack("label").rename(columns={0: "real", 1: "spoof"})
        print(tab.to_string(), "\n")


if __name__ == "__main__":
    main()
