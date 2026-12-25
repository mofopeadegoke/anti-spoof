"""Step 6: evaluate the models on the three TEST sets (live = genuine class).

Test sets (never used for training or choosing thresholds):
  CelebA-Spoof official test split | NUAA people 0011-0016 | LCC-FASD official test list
Models:
  Gray LBP + SVM, Color LBP + LPQ (fusion)  - from features/test_*.npy + models/ (texture_models.py)
  Color LBP only, Color LPQ only            - the two parts of the fusion, for the report
  CNN (MobileNetV3)                         - scores from outputs/cnn_test_scores.csv (train_cnn.py)
  Hybrid (LBP+LPQ + CNN)                    - average of the two rescaled scores (src/hybrid.py)
Each model uses its own fixed threshold (texture: training CV; CNN: validation set).

Positive class for TPR / FPR / PPV = SPOOF (the model's job is to detect attacks):
  TP = spoof called spoof, FN = spoof called real (accepted), FP = real called spoof, TN = real called real
  TPR = TP/(TP+FN) = 1 - FAR    FPR = FP/(FP+TN) = FRR    PPV = TP/(TP+FP)    ACC = (TP+TN)/all

Saves:
  outputs/metrics.csv      one row per test set and model: Accuracy, FAR, FRR, HTER, TPR, FPR, PPV,
                           TP/FN/FP/TN counts, AUC, threshold (+ ms per face for the main models)
  outputs/confusion_matrices.png   2x2 confusion matrix per test set and main model
  outputs/roc.png          ROC of the 3 main models, one panel per test set
  outputs/per_attack.csv   FAR per CelebA spoof type 1-10, per attack group, plus NUAA prints and
                           LCC-FASD screen replays, for the 3 main models
  outputs/per_attack.png   grouped bar chart of the same

Run:  python src/evaluate.py
"""
import json
import time
from pathlib import Path

import cv2
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score, roc_curve

from cnn import load_model, predict_spoof_prob
from features import FaceDetector, crop_face, load_dataset_face
from hybrid import HYBRID_NAME, HYBRID_THRESHOLD, TEXTURE_PART, hybrid_score
from texture_models import load_texture_models

ROOT = Path(__file__).resolve().parents[1]
DATA, FEAT, MODELS, OUT = ROOT / "data", ROOT / "features", ROOT / "models", ROOT / "outputs"

CNN_NAME = "CNN (MobileNetV3)"
MODEL_NAMES = ["Gray LBP + SVM", "Color LBP + LPQ", CNN_NAME, HYBRID_NAME]   # shown in plots
PART_NAMES = ["Color LBP only", "Color LPQ only"]                     # extra rows in metrics.csv
KINDS = ["gray_lbp", "color_lbp", "color_lpq"]
SETS = {"celeba": "CelebA-Spoof", "nuaa": "NUAA (new people)", "lcc": "LCC-FASD"}
COLORS = {"Gray LBP + SVM": "#257de0", "Color LBP + LPQ": "#f47230", CNN_NAME: "#00b894",
          HYBRID_NAME: "#8e44ad"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
TYPE_NAMES = {1: "Photo", 2: "Poster", 3: "A4", 4: "Face mask", 5: "Upper-body mask",
              6: "Region mask", 7: "PC", 8: "Pad", 9: "Phone", 10: "3D mask"}
GROUPS = {"Prints (1-3)": [1, 2, 3], "Paper masks (4-6)": [4, 5, 6],
          "Screens (7-9)": [7, 8, 9], "3D mask (10)": [10]}
N_SPEED = 200  # faces used for timing

plt.rcParams.update({"font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 11,
                     "axes.spines.top": False, "axes.spines.right": False})


def face_of(row, det):
    """Face crop exactly as in extract_features.py: BB box for CelebA, the detector otherwise."""
    if row.dataset == "celeba":
        return load_dataset_face(DATA / row.path)
    img = cv2.imread(str(DATA / row.path))
    box = det.detect(img)
    return None if box is None else crop_face(img, box)


def cnn_scores(meta):
    """CNN P(spoof) for every test row.

    New format (train_cnn.py, local GPU): outputs/cnn_test_scores.csv covers all three test sets.
    Old format (Colab notebook, CelebA only): NUAA/LCC scores are computed here on the CPU and cached
    in outputs/cnn_test_scores_extra.csv.
    """
    scores = pd.read_csv(OUT / "cnn_test_scores.csv")
    if "dataset" in scores.columns:
        s = scores.set_index("path")
        missing = set(meta.path) - set(s.index)
        assert not missing, f"cnn_test_scores.csv is missing {len(missing)} test faces: rerun train_cnn.py"
        return s.loc[meta.path, "spoof_probability"].values.astype(float)
    colab = scores
    colab["path"] = "celeba/CelebA_Spoof/" + colab.path
    cache_path = OUT / "cnn_test_scores_extra.csv"
    cache = pd.read_csv(cache_path) if cache_path.exists() else pd.DataFrame(columns=["path", "spoof_probability"])
    todo = meta[(meta.dataset != "celeba") & ~meta.path.isin(cache.path)]
    if len(todo):
        print(f"CNN: scoring {len(todo)} NUAA/LCC test faces on the CPU (cached afterwards) ...", flush=True)
        cnn, det, rows, t0 = load_model(MODELS / "cnn_mobilenetv3.pt"), FaceDetector(), [], time.time()
        for i, r in enumerate(todo.itertuples()):
            rows.append({"path": r.path, "spoof_probability": predict_spoof_prob(cnn, face_of(r, det))})
            if (i + 1) % 1000 == 0:
                print(f"  {i + 1}/{len(todo)}  ({time.time() - t0:.0f}s)", flush=True)
        cache = pd.concat([cache, pd.DataFrame(rows)], ignore_index=True)
        cache.to_csv(cache_path, index=False)
    s = pd.concat([colab[["path", "spoof_probability"]], cache]).drop_duplicates("path").set_index("path")
    return s.loc[meta.path, "spoof_probability"].values.astype(float)


def time_models(meta, models):
    """Average ms per face crop: preprocessing + features + classifier (face detection not included)."""
    rows = meta[meta.dataset == "celeba"].sample(N_SPEED, random_state=42)
    faces = [load_dataset_face(DATA / p) for p in rows.path]
    ms = {}
    for name, fn in models.items():
        for f in faces[:10]:  # warm-up
            fn(f)
        t0 = time.perf_counter()
        for f in faces:
            fn(f)
        ms[name] = (time.perf_counter() - t0) / len(faces) * 1000
    return ms


def rates(y, spoof_pred):
    """FAR = spoofs accepted as live / all spoofs; FRR = live rejected as spoof / all live."""
    far = ((spoof_pred == 0) & (y == 1)).sum() / max((y == 1).sum(), 1)
    frr = ((spoof_pred == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)
    return far, frr


def plot_roc(meta, scores, metrics):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9))
    for ax, (ds, title) in zip(axes, SETS.items()):
        m = (meta.dataset == ds).values
        y = meta.label.values[m]
        for name in MODEL_NAMES:
            fpr, tpr, _ = roc_curve(y, scores[name][m])   # positive = spoof
            row = metrics[(metrics.test_set == title) & (metrics.model == name)].iloc[0]
            ax.plot(1 - tpr, 1 - fpr, color=COLORS[name], lw=2, label=f"{name}  (AUC = {row.AUC:.3f})")
            ax.plot(row.FAR, 1 - row.FRR, "o", ms=8, color=COLORS[name], mec="white", mew=2, zorder=5)
        ax.plot([0, 1], [0, 1], ls=":", color=TEXT2, lw=1)
        ax.grid(color=GRID, lw=0.8)
        ax.set(xlim=(0, 1), ylim=(0, 1.01), title=f"{title}  ({(y == 0).sum()} real, {(y == 1).sum()} spoof)",
               xlabel="FAR  (spoofs accepted as live)", ylabel="1 - FRR  (live faces accepted)")
        ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.text(0.5, 0.005, "Dots = operating point at each model's fixed threshold (chosen on training/validation data)",
             ha="center", color=TEXT2, fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "roc.png", dpi=150)
    plt.close(fig)


def plot_confusion(metrics):
    """Grid of 2x2 confusion matrices: rows = test sets, columns = main models."""
    fig, axes = plt.subplots(len(SETS), len(MODEL_NAMES), figsize=(3.3 * len(MODEL_NAMES), 3.1 * len(SETS)))
    for r, title in enumerate(SETS.values()):
        for c, name in enumerate(MODEL_NAMES):
            ax, row = axes[r, c], metrics[(metrics.test_set == title) & (metrics.model == name)].iloc[0]
            cm = np.array([[row.TN, row.FP], [row.FN, row.TP]])        # rows: true real / spoof
            frac = cm / cm.sum(axis=1, keepdims=True)                   # share of each true class
            ax.imshow(frac, cmap="Blues", vmin=0, vmax=1)
            for i in range(2):
                for j in range(2):
                    ax.text(j, i, f"{cm[i, j]}\n({frac[i, j] * 100:.1f}%)", ha="center", va="center",
                            fontsize=9, color="white" if frac[i, j] > 0.6 else TEXT)
            ax.set_xticks([0, 1], ["called real", "called spoof"], fontsize=8)
            ax.set_yticks([0, 1], ["real", "spoof"], fontsize=8)
            ax.tick_params(length=0)
            for sp in ax.spines.values():
                sp.set_visible(False)
            if r == 0:
                ax.set_title(name, fontsize=10)
            if c == 0:
                ax.set_ylabel(f"{title}\ntrue class", fontsize=9)
    fig.text(0.5, 0.005, "Counts, with the share of each true class (row) in brackets. "
             "Positive class = spoof: TP bottom-right, FN bottom-left, FP top-right, TN top-left.",
             ha="center", color=TEXT2, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    fig.savefig(OUT / "confusion_matrices.png", dpi=150)
    plt.close(fig)


def per_attack_table(meta, preds):
    rows = []
    def add(attack, level, mask):
        rows.append({"attack": attack, "level": level, "n": int(mask.sum()),
                     **{n: (preds[n][mask] == 0).mean() for n in MODEL_NAMES}})
    cel = (meta.dataset == "celeba").values
    for t, tname in TYPE_NAMES.items():
        add(f"{t}. {tname}", "type", cel & (meta.spoof_type == t).values)
    for g, types in GROUPS.items():
        add(g, "group", cel & meta.spoof_type.isin(types).values)
    add("NUAA prints", "group", ((meta.dataset == "nuaa") & (meta.label == 1)).values)
    add("LCC-FASD screens", "group", ((meta.dataset == "lcc") & (meta.label == 1)).values)
    return pd.DataFrame(rows)


def plot_per_attack(table):
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.9), gridspec_kw={"width_ratios": [10, 6]})
    w = 0.8 / len(MODEL_NAMES)
    top = max(table[MODEL_NAMES].values.max() * 100, 1)
    for ax, level, title in [(axes[0], "type", "CelebA-Spoof: FAR per spoof type"),
                             (axes[1], "group", "FAR per attack group")]:
        t = table[table.level == level].reset_index(drop=True)
        x = np.arange(len(t))
        for i, name in enumerate(MODEL_NAMES):
            v = t[name].values * 100
            off = (i - (len(MODEL_NAMES) - 1) / 2) * w
            ax.bar(x + off, v, w, color=COLORS[name], edgecolor="white", linewidth=1.5,
                   label=name, zorder=3)
            for xi, vi in zip(x + off, v):
                ax.text(xi, vi + top * 0.012, f"{vi:.0f}" if vi >= 10 else f"{vi:.1f}",
                        ha="center", va="bottom", fontsize=6, color=TEXT)
        ax.set_xticks(x, [a.split(". ")[-1] for a in t.attack], rotation=30, ha="right")
        ax.set_ylabel("FAR (%)  - lower is better")
        ax.set_ylim(0, top * 1.12)
        ax.set_title(title)
        ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(MODEL_NAMES), frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(OUT / "per_attack.png", dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    meta = pd.read_csv(FEAT / "test_meta.csv")
    feats = {k: np.load(FEAT / f"test_{k}.npy") for k in KINDS}
    texture = load_texture_models(MODELS, include_parts=True)
    scores = {name: m.prob_from_features(feats) for name, m in texture.items()}
    thresholds = {name: m.threshold for name, m in texture.items()}
    scores[CNN_NAME] = cnn_scores(meta)
    thresholds[CNN_NAME] = json.loads((MODELS / "cnn_threshold.json").read_text())["threshold"]
    scores[HYBRID_NAME] = hybrid_score(scores[TEXTURE_PART], thresholds[TEXTURE_PART],
                                       scores[CNN_NAME], thresholds[CNN_NAME])
    thresholds[HYBRID_NAME] = HYBRID_THRESHOLD

    print(f"Timing {N_SPEED} faces per model on this CPU ...", flush=True)
    cnn = load_model(MODELS / "cnn_mobilenetv3.pt")
    ms = time_models(meta, {**{n: texture[n] for n in MODEL_NAMES[:2]},
                            CNN_NAME: lambda f: predict_spoof_prob(cnn, f),
                            HYBRID_NAME: lambda f: hybrid_score(texture[TEXTURE_PART](f), thresholds[TEXTURE_PART],
                                                                predict_spoof_prob(cnn, f), thresholds[CNN_NAME])})

    preds = {n: (scores[n] >= thresholds[n]).astype(int) for n in scores}
    rows = []
    for ds, title in SETS.items():
        m = (meta.dataset == ds).values
        y = meta.label.values[m]
        for name in MODEL_NAMES + PART_NAMES:
            far, frr = rates(y, preds[name][m])
            pr = preds[name][m]
            tp, fn = int(((pr == 1) & (y == 1)).sum()), int(((pr == 0) & (y == 1)).sum())
            fp, tn = int(((pr == 1) & (y == 0)).sum()), int(((pr == 0) & (y == 0)).sum())
            rows.append({"test_set": title, "model": name, "n_real": int((y == 0).sum()),
                         "n_spoof": int((y == 1).sum()), "Accuracy": (pr == y).mean(),
                         "FAR": far, "FRR": frr, "HTER": (far + frr) / 2,
                         "TPR": tp / max(tp + fn, 1), "FPR": fp / max(fp + tn, 1), "PPV": tp / max(tp + fp, 1),
                         "TP": tp, "FN": fn, "FP": fp, "TN": tn, "AUC": roc_auc_score(y, scores[name][m]),
                         "threshold": thresholds[name], "ms_per_face": ms.get(name, np.nan)})
    metrics = pd.DataFrame(rows)
    metrics.round(4).to_csv(OUT / "metrics.csv", index=False)

    table = per_attack_table(meta, preds)
    table.round(4).to_csv(OUT / "per_attack.csv", index=False)
    plot_roc(meta, scores, metrics)
    plot_confusion(metrics)
    plot_per_attack(table)

    show = metrics.drop(columns=["n_real", "n_spoof"]).copy()
    show = show.drop(columns=["TP", "FN", "FP", "TN"])
    for c in ["Accuracy", "FAR", "FRR", "HTER", "TPR", "FPR", "PPV"]:
        show[c] = (show[c] * 100).map("{:.2f}%".format)
    show["AUC"] = show["AUC"].map("{:.4f}".format)
    show["threshold"] = show["threshold"].map("{:.3f}".format)
    show["ms_per_face"] = show["ms_per_face"].map(lambda v: "" if np.isnan(v) else f"{v:.1f}")
    pd.set_option("display.width", 250)
    for title in SETS.values():
        n = metrics[metrics.test_set == title].iloc[0]
        print(f"\nTEST SET: {title} ({n.n_real} real, {n.n_spoof} spoof)")
        print(show[show.test_set == title].drop(columns="test_set").to_string(index=False))

    pa = table.copy()
    for n in MODEL_NAMES:
        pa[n] = (pa[n] * 100).map("{:.1f}%".format)
    print("\nFAR per attack (spoofs accepted as live):")
    print(pa.drop(columns="level").to_string(index=False))
    print("\nConfusion matrices (positive = spoof):")
    print(metrics[metrics.model.isin(MODEL_NAMES)][["test_set", "model", "TP", "FN", "FP", "TN"]].to_string(index=False))
    print("\nSaved: outputs/metrics.csv, roc.png, confusion_matrices.png, per_attack.csv, per_attack.png")


if __name__ == "__main__":
    main()
