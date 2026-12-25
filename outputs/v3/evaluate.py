"""Step 6: evaluate all three models on the TEST set (live = genuine class).

Models: Gray LBP + SVM, Color LBP + SVM (features/ + models/), CNN (outputs/cnn_test_scores.csv).
Each model uses its own threshold chosen earlier (SVMs: train CV, CNN: validation), unchanged.

Saves:
  outputs/metrics.csv        Accuracy, FAR, FRR, HTER, AUC, threshold, ms per face
  outputs/roc.png            ROC of all 3 models (full + zoomed), with AUC and operating points
  outputs/per_attack.csv     FAR per spoof type 1-10 and per attack group, for all 3 models
  outputs/per_attack.png     grouped bar chart of the same

Run:  python src/evaluate.py
"""
import json
import time
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score, roc_curve

from cnn import load_model, predict_spoof_prob
from features import color_lbp, gray_lbp, load_dataset_face

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "celeba" / "CelebA_Spoof"
FEAT, MODELS, OUT = ROOT / "features", ROOT / "models", ROOT / "outputs"

MODEL_NAMES = ["Gray LBP + SVM", "Color LBP + SVM", "CNN (MobileNetV3)"]
COLORS = {"Gray LBP + SVM": "#257de0", "Color LBP + SVM": "#f47230", "CNN (MobileNetV3)": "#00b894"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
TYPE_NAMES = {1: "Photo", 2: "Poster", 3: "A4", 4: "Face mask", 5: "Upper-body mask",
              6: "Region mask", 7: "PC", 8: "Pad", 9: "Phone", 10: "3D mask"}
GROUPS = {"Prints (1-3)": [1, 2, 3], "Paper masks (4-6)": [4, 5, 6],
          "Screens (7-9)": [7, 8, 9], "3D mask (10)": [10]}
N_SPEED = 200  # faces used for timing

plt.rcParams.update({"font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 11,
                     "axes.spines.top": False, "axes.spines.right": False})


def load_scores():
    """Spoof probability of every test image for each model, aligned to features/test_meta.csv."""
    meta = pd.read_csv(FEAT / "test_meta.csv", dtype={"subject": str})
    thr = json.loads((MODELS / "thresholds.json").read_text())
    scores, thresholds, svms = {}, {}, {}
    for kind, name in [("gray", MODEL_NAMES[0]), ("color", MODEL_NAMES[1])]:
        svms[kind] = joblib.load(MODELS / f"{kind}_svm.joblib")
        scores[name] = svms[kind].predict_proba(np.load(FEAT / f"test_{kind}.npy"))[:, 1]
        thresholds[name] = thr[kind]["threshold"]

    cnn = pd.read_csv(OUT / "cnn_test_scores.csv").set_index("path").loc[meta.path]
    assert len(cnn) == len(meta) and (cnn.spoof_type.values == meta.spoof_type.values).all()
    scores[MODEL_NAMES[2]] = cnn.spoof_probability.values
    thresholds[MODEL_NAMES[2]] = json.loads((MODELS / "cnn_threshold.json").read_text())["threshold"]
    return meta, scores, thresholds, svms


def time_models(meta, svms):
    """Average ms per face crop: preprocessing + features + classifier (face detection/crop not included)."""
    faces = [load_dataset_face(DATA / p) for p in meta.path.sample(N_SPEED, random_state=42)]
    cnn = load_model(MODELS / "cnn_mobilenetv3.pt")
    fns = {
        MODEL_NAMES[0]: lambda f: svms["gray"].predict_proba(gray_lbp(f)[None])[0, 1],
        MODEL_NAMES[1]: lambda f: svms["color"].predict_proba(color_lbp(f)[None])[0, 1],
        MODEL_NAMES[2]: lambda f: predict_spoof_prob(cnn, f),
    }
    ms = {}
    for name, fn in fns.items():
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


def plot_roc(y, scores, thresholds, metrics):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, zoom in zip(axes, [False, True]):
        for name in MODEL_NAMES:
            fpr, tpr, _ = roc_curve(y, scores[name])     # positive = spoof
            far, gar = 1 - tpr, 1 - fpr                   # x: spoofs accepted, y: live accepted
            ax.plot(far, gar, color=COLORS[name], lw=2,
                    label=f"{name}  (AUC = {metrics.loc[name, 'AUC']:.3f})")
            m = metrics.loc[name]
            ax.plot(m.FAR, 1 - m.FRR, "o", ms=8, color=COLORS[name], mec="white", mew=2, zorder=5)
        ax.plot([0, 1], [0, 1], ls=":", color=TEXT2, lw=1)
        ax.grid(color=GRID, lw=0.8)
        ax.set_xlabel("FAR  (spoofs accepted as live)")
        ax.set_ylabel("1 - FRR  (live faces accepted)")
        if zoom:
            ax.set(xlim=(0, 0.3), ylim=(0.7, 1.001), title="Zoom: top-left corner")
        else:
            ax.set(xlim=(0, 1), ylim=(0, 1.01), title="ROC on the test set (live = genuine)")
            ax.legend(loc="lower right", frameon=False)
    fig.text(0.5, 0.005, "Dots = operating point at each model's fixed threshold (chosen on training/validation data)",
             ha="center", color=TEXT2, fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "roc.png", dpi=150)
    plt.close(fig)


def per_attack_table(meta, preds):
    rows = []
    for t, tname in TYPE_NAMES.items():
        mask = (meta.spoof_type == t).values
        rows.append({"attack": f"{t}. {tname}", "level": "type", "n": int(mask.sum()),
                     **{n: (preds[n][mask] == 0).mean() for n in MODEL_NAMES}})
    for g, types in GROUPS.items():
        mask = meta.spoof_type.isin(types).values
        rows.append({"attack": g, "level": "group", "n": int(mask.sum()),
                     **{n: (preds[n][mask] == 0).mean() for n in MODEL_NAMES}})
    return pd.DataFrame(rows)


def plot_per_attack(table):
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [10, 4.6]})
    w = 0.27
    for ax, level, title in [(axes[0], "type", "FAR per spoof type"),
                             (axes[1], "group", "FAR per attack group")]:
        t = table[table.level == level].reset_index(drop=True)
        x = np.arange(len(t))
        top = max(table[MODEL_NAMES].values.max() * 100, 1)
        for i, name in enumerate(MODEL_NAMES):
            v = t[name].values * 100
            ax.bar(x + (i - 1) * w, v, w, color=COLORS[name], edgecolor="white", linewidth=1.5,
                   label=name, zorder=3)
            for xi, vi in zip(x + (i - 1) * w, v):
                ax.text(xi, vi + top * 0.012, f"{vi:.0f}" if vi >= 10 else f"{vi:.1f}",
                        ha="center", va="bottom", fontsize=7, color=TEXT)
        ax.set_xticks(x, [a.split(". ")[-1] for a in t.attack], rotation=30 if level == "type" else 15,
                      ha="right")
        ax.set_ylabel("FAR (%)  - lower is better")
        ax.set_ylim(0, top * 1.12)
        ax.set_title(title)
        ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(OUT / "per_attack.png", dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    meta, scores, thresholds, svms = load_scores()
    y = meta.label.values

    print(f"Timing {N_SPEED} faces per model on this CPU ...")
    ms = time_models(meta, svms)

    preds, rows = {}, []
    for name in MODEL_NAMES:
        preds[name] = (scores[name] >= thresholds[name]).astype(int)
        far, frr = rates(y, preds[name])
        rows.append({"model": name, "Accuracy": (preds[name] == y).mean(), "FAR": far, "FRR": frr,
                     "HTER": (far + frr) / 2, "AUC": roc_auc_score(y, scores[name]),
                     "threshold": thresholds[name], "ms_per_face": ms[name]})
    metrics = pd.DataFrame(rows).set_index("model")
    metrics.round(4).to_csv(OUT / "metrics.csv")

    table = per_attack_table(meta, preds)
    table.round(4).to_csv(OUT / "per_attack.csv", index=False)
    plot_roc(y, scores, thresholds, metrics)
    plot_per_attack(table)

    show = metrics.copy()
    for c in ["Accuracy", "FAR", "FRR", "HTER"]:
        show[c] = (show[c] * 100).map("{:.2f}%".format)
    show["AUC"] = show["AUC"].map("{:.4f}".format)
    show["threshold"] = show["threshold"].map("{:.3f}".format)
    show["ms_per_face"] = show["ms_per_face"].map("{:.1f}".format)
    print(f"\nTEST SET ({len(y)} images: {(y == 0).sum()} live, {(y == 1).sum()} spoof)")
    print(show.to_string())

    pa = table.copy()
    for n in MODEL_NAMES:
        pa[n] = (pa[n] * 100).map("{:.1f}%".format)
    print("\nFAR per attack (spoofs accepted as live):")
    print(pa.drop(columns="level").to_string(index=False))
    print("\nSaved: outputs/metrics.csv, roc.png, per_attack.csv, per_attack.png")


if __name__ == "__main__":
    main()
