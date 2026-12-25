"""Build data/mix.csv: the training and test images from all three datasets.

Training mix (per class, real and spoof in equal numbers), weighted towards webcam-style data:
  LCC-FASD      40%  selfie/webcam-style real faces + screen-replay attacks (official train list)
  NUAA          35%  real webcam frames + printed-photo attacks (people 0001-0010)
  CelebA-Spoof  25%  celebrity photos + all 10 attack types (official train split, spoof types balanced)
The size is set by the smallest pool: all of LCC-FASD's ~1,550 real training faces = 40%.

Test sets (never used for training):
  CelebA-Spoof official test split (all), NUAA people 0011-0016 (all), LCC-FASD official test list (all).
Your webcam clips (webcam_data/) are a fourth test set, used by eval_webcam.py only.

Columns: path (relative to data/), dataset, split, group (person / subject id, for grouped CV),
         label (0 real, 1 spoof), spoof_type (CelebA type 1-10, 0 = live, -1 = not labelled)

Run:  python src/make_mix.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SHARE = {"lcc": 0.40, "nuaa": 0.35, "celeba": 0.25}
SEED = 42


def celeba():
    df = pd.read_csv(DATA / "subset.csv", dtype={"subject": str})
    return pd.DataFrame({"path": "celeba/CelebA_Spoof/" + df.path, "dataset": "celeba", "split": df.split,
                         "group": "celeba_" + df.subject, "label": df.label, "spoof_type": df.spoof_type})


def nuaa():
    rows = []
    for kind, label in [("ClientRaw", 0), ("ImposterRaw", 1)]:
        for person in sorted((DATA / "nuaa/raw" / kind).iterdir()):
            for f in sorted(person.glob("*.jpg")):
                rows.append({"path": f.relative_to(DATA).as_posix(), "dataset": "nuaa",
                             "split": "train" if person.name <= "0010" else "test",
                             "group": "nuaa_" + person.name, "label": label, "spoof_type": -label})
    return pd.DataFrame(rows)


def lcc():
    rows, folder = [], DATA / "lcc_fasd/LCC_FASD"
    for listfile, label, split in [("CLIENT_TRAIN.txt", 0, "train"), ("IMPOSTER_TRAIN.txt", 1, "train"),
                                   ("CLIENT_TEST.txt", 0, "test"), ("IMPOSTER_TEST.txt", 1, "test")]:
        for line in open(folder / listfile):
            name = line.strip().rsplit("/", 1)[-1]
            if not name:
                continue
            m = re.search(r"_id(\d+)_", name)   # person id in the file name, if there is one
            rows.append({"path": f"lcc_fasd/LCC_FASD/{name}", "dataset": "lcc", "split": split,
                         "group": f"lcc_id{m.group(1)}" if m else f"lcc_{name}", "label": label,
                         "spoof_type": -label})
    return pd.DataFrame(rows)


def main():
    pools = {"celeba": celeba(), "nuaa": nuaa(), "lcc": lcc()}
    for name, df in pools.items():
        missing = sum(not (DATA / p).exists() for p in df.path)
        assert missing == 0, f"{name}: {missing} files missing"

    # per-class size: as large as the smallest pool allows at its share
    per_class = min(int((pools[n][(pools[n].split == "train") & (pools[n].label == lab)].shape[0]) / s)
                    for n, s in SHARE.items() for lab in (0, 1))
    parts = []
    for name, s in SHARE.items():
        tr = pools[name][pools[name].split == "train"]
        n = int(round(per_class * s))
        for lab in (0, 1):
            pool = tr[tr.label == lab]
            if name == "celeba" and lab == 1:   # same number of every attack type
                parts += [g.sample(n // 10, random_state=SEED) for _, g in pool.groupby("spoof_type")]
            else:
                parts.append(pool.sample(n, random_state=SEED))
        parts.append(pools[name][pools[name].split == "test"])
    mix = pd.concat(parts, ignore_index=True)
    mix.to_csv(DATA / "mix.csv", index=False)

    print(f"Per class in training: {per_class}  (shares {SHARE})\n")
    tab = mix.groupby(["split", "dataset", "label"]).size().unstack("label").rename(columns={0: "real", 1: "spoof"})
    tab["total"] = tab.sum(axis=1)
    print(tab.to_string())
    for split in ["train", "test"]:
        print(f"{split}: {(mix.split == split).sum()} images")
    print("\nSaved data/mix.csv")


if __name__ == "__main__":
    main()
