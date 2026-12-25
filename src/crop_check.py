"""Step 2 check: save sample face crops so we can verify the box scaling by eye.

Takes 2 images per class (live + each of the 10 spoof types) = 22 samples and saves:
  outputs/crop_check/<n>_<type>.jpg  : full image with the box drawn | 64x64 crop (enlarged)
  outputs/crop_check/_grid.jpg       : all 64x64 crops in one picture
It also prints the feature sizes for one face.

Run:  python src/crop_check.py
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from features import (color_lbp, crop_face, gray_lbp, read_dataset_box,
                      resize_face)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "celeba" / "CelebA_Spoof"
OUT = ROOT / "outputs" / "crop_check"
NAMES = ["live", "photo", "poster", "a4", "facemask", "upperbody", "regionmask",
         "pc", "pad", "phone", "3dmask"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "subset.csv")
    sample = df.groupby("spoof_type").sample(2, random_state=42).sort_values("spoof_type")

    tiles = []
    for i, row in enumerate(sample.itertuples()):
        img = cv2.imread(str(DATA / row.path))
        box = read_dataset_box(DATA / row.path, img.shape[1], img.shape[0])
        face = resize_face(crop_face(img, box))

        # left: full image with box (height 256), right: crop enlarged to 256
        vis = img.copy()
        x, y, w, h = (int(v) for v in box)
        cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), max(2, img.shape[0] // 150))
        vis = cv2.resize(vis, (int(vis.shape[1] * 256 / vis.shape[0]), 256))
        big = cv2.resize(face, (256, 256), interpolation=cv2.INTER_NEAREST)
        name = f"{i:02d}_{NAMES[row.spoof_type]}"
        cv2.imwrite(str(OUT / f"{name}.jpg"), np.hstack([vis, big]))

        tile = cv2.resize(face, (128, 128), interpolation=cv2.INTER_NEAREST)
        cv2.putText(tile, NAMES[row.spoof_type], (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
        tiles.append(tile)

    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 6)
    grid = np.vstack([np.hstack(tiles[r:r + 6]) for r in range(0, len(tiles), 6)])
    cv2.imwrite(str(OUT / "_grid.jpg"), grid)
    print(f"Saved {len(sample)} crop checks -> {OUT.relative_to(ROOT)}")
    print("gray_lbp shape:", gray_lbp(face).shape, " sum:", round(float(gray_lbp(face).sum()), 3))
    print("color_lbp shape:", color_lbp(face).shape)


if __name__ == "__main__":
    main()
