"""Step 1: build data/subset.csv from the official CelebA-Spoof label files.

What it does:
  - Reads metas/intra_test/train_label.json and test_label.json.
  - Keeps only entries whose image file actually exists on disk
    (we only downloaded a subset), and which have a _BB.txt box file.
  - Writes data/subset.csv with columns: path, split, subject, label, spoof_type
      label: 0 = live, 1 = spoof   (label = spoof_type > 0)
  - Prints counts per split and spoof type, and checks that label index 43
    agrees with index 40.

Run:  python src/make_subset.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "celeba" / "CelebA_Spoof"
OUT_CSV = ROOT / "data" / "subset.csv"

SPOOF_NAMES = {
    0: "Live", 1: "Photo", 2: "Poster", 3: "A4",
    4: "Face mask", 5: "Upper-body mask", 6: "Region mask",
    7: "PC", 8: "Pad", 9: "Phone", 10: "3D mask",
}


def load_split(split):
    labels = json.loads((DATA / "metas" / "intra_test" / f"{split}_label.json").read_text())
    rows, missing_img, missing_bb, flag_mismatch = [], 0, 0, 0
    for rel_path, vals in labels.items():
        img = DATA / rel_path
        if not img.exists():
            missing_img += 1
            continue
        if not img.with_name(img.stem + "_BB.txt").exists():
            missing_bb += 1
            continue
        spoof_type = int(vals[40])
        label = int(spoof_type > 0)
        if int(vals[43]) != label:
            flag_mismatch += 1
        rows.append({
            "path": rel_path,
            "split": split,
            "subject": rel_path.split("/")[2],
            "label": label,
            "spoof_type": spoof_type,
        })
    print(f"[{split}] label entries: {len(labels):,}  on disk: {len(rows):,}  "
          f"(skipped: {missing_img:,} no image, {missing_bb:,} no BB file)  "
          f"index43 vs index40 mismatches: {flag_mismatch}")
    return rows


def main():
    df = pd.DataFrame(load_split("train") + load_split("test"))
    df.to_csv(OUT_CSV, index=False)
    print(f"\nSaved {len(df):,} rows -> {OUT_CSV.relative_to(ROOT)}\n")

    table = df.groupby(["spoof_type", "split"]).size().unstack(fill_value=0)[["train", "test"]]
    table.insert(0, "name", [SPOOF_NAMES[t] for t in table.index])
    print("Images per spoof type:")
    print(table.to_string())
    print("\nLive vs spoof:")
    print(df.groupby(["split", "label"]).size().unstack().rename(columns={0: "live", 1: "spoof"}).to_string())
    print("\nSubjects:", df[df.split == "train"].subject.nunique(), "train,",
          df[df.split == "test"].subject.nunique(), "test,",
          "overlap:", len(set(df[df.split == "train"].subject) & set(df[df.split == "test"].subject)))


if __name__ == "__main__":
    main()
