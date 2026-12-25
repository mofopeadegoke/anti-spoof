"""Measure how the webcam face detector's box differs from the dataset's BB box.

The models were trained on crops from the dataset's BB boxes. In the app we only have
the detector's box, so we reshape it to look like a BB box. This script runs the detector
on live training images and prints the median shift/scale to put into BOX_ADJUST in
src/features.py. It also saves side-by-side crops to outputs/box_check/.

Run:  python src/calibrate_box.py
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from features import FaceDetector, crop_face, read_dataset_box, resize_face

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "celeba" / "CelebA_Spoof"
N_IMAGES = 400

meta = pd.read_csv(ROOT / "data" / "subset.csv")
live = meta[(meta.split == "train") & (meta.label == 0)].sample(N_IMAGES, random_state=42)

det = FaceDetector()
rows = []
for p in live.path:
    img = cv2.imread(str(DATA / p))
    if img is None:
        continue
    raw = det.raw_box(img)
    if raw is None:
        continue
    bx, by, bw, bh = read_dataset_box(DATA / p, img.shape[1], img.shape[0])
    x, y, w, h = raw
    rows.append({
        "dx": ((bx + bw / 2) - (x + w / 2)) / w,  # centre shift, in detector-box widths
        "dy": ((by + bh / 2) - (y + h / 2)) / h,
        "sw": bw / w,                               # size ratio
        "sh": bh / h,
    })

df = pd.DataFrame(rows)
print(f"Detector found a face in {len(df)}/{len(live)} live images")
print(df.describe().loc[["mean", "50%", "std"]].round(3))
adj = {k: round(float(df[k].median()), 3) for k in ["dx", "dy", "sw", "sh"]}
print("\nPut this in src/features.py:\nBOX_ADJUST =", adj)

# Visual check: dataset BB crop | adjusted detector crop, for 10 images
import features
features.BOX_ADJUST = adj
out = ROOT / "outputs" / "box_check"
out.mkdir(parents=True, exist_ok=True)
for i, p in enumerate(live.path[:10]):
    img = cv2.imread(str(DATA / p))
    box = det.detect(img)
    if box is None:
        continue
    a = resize_face(crop_face(img, read_dataset_box(DATA / p, img.shape[1], img.shape[0])))
    b = resize_face(crop_face(img, box))
    pair = cv2.resize(np.hstack([a, b]), (256, 128), interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(str(out / f"{i:02d}.jpg"), pair)
print(f"Saved comparison crops (left = dataset box, right = detector) to {out}")
