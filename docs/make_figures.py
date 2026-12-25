"""Builds the extra report/presentation figures in docs/figures/ (no dataset or webcam face images).

Run:  .venv-gpu\\Scripts\\python docs/make_figures.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
C_GRAY, C_COLOR, C_CNN, C_HYB = "#257de0", "#f47230", "#00b894", "#8e44ad"
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.edgecolor": TEXT2,
                     "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2,
                     "axes.spines.top": False, "axes.spines.right": False})


def box(ax, x, y, w, h, text, fc="#f3f6fb", ec="#7a8aa0", size=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=TEXT,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, color="#55606e", lw=1.2))


# ---------- 1. pipeline ----------
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.set(xlim=(0, 12.2), ylim=(0, 4.6)); ax.axis("off")
box(ax, 0.05, 2.1, 1.55, 0.8, "Image /\nwebcam frame", fc="#eef1f5")
box(ax, 1.9, 2.1, 1.75, 0.8, "Face crop\nBB box or YuNet\n+ box adjust")
box(ax, 3.95, 2.1, 1.65, 0.8, "Resize + JPEG\nq60 (train:\nrandom q40-80)")
arrow(ax, 1.6, 2.5, 1.9, 2.5); arrow(ax, 3.65, 2.5, 3.95, 2.5)
box(ax, 5.95, 3.55, 1.7, 0.7, "128x128 grey", fc="#e6f0fc", ec=C_GRAY)
box(ax, 5.95, 2.15, 1.7, 0.7, "128x128\nY Cr Cb H S V", fc="#fdeee5", ec=C_COLOR)
box(ax, 5.95, 0.75, 1.7, 0.7, "224x224 RGB\ndetail cap 112px", fc="#e3f7f2", ec=C_CNN, size=8.5)
for y in (3.9, 2.5, 1.1):
    arrow(ax, 5.6, 2.5, 5.95, y)
box(ax, 8.0, 3.55, 1.75, 0.7, "LBP R=1,2\n(118) -> SVM", fc="#e6f0fc", ec=C_GRAY)
box(ax, 8.0, 2.55, 1.75, 0.6, "colour LBP\n(708) -> SVM", fc="#fdeee5", ec=C_COLOR, size=8.5)
box(ax, 8.0, 1.85, 1.75, 0.6, "colour LPQ\n(1536) -> SVM", fc="#fdeee5", ec=C_COLOR, size=8.5)
box(ax, 8.0, 0.75, 1.75, 0.7, "MobileNetV3-\nLarge (fine-tuned)", fc="#e3f7f2", ec=C_CNN, size=8.5)
arrow(ax, 7.65, 3.9, 8.0, 3.9); arrow(ax, 7.65, 2.55, 8.0, 2.85); arrow(ax, 7.65, 2.45, 8.0, 2.15)
arrow(ax, 7.65, 1.1, 8.0, 1.1)
box(ax, 10.3, 0.95, 1.85, 3.3, "Decision\n\nP(spoof) >=\nthreshold\n-> SPOOF\nelse REAL\n\nthreshold fixed on\ntraining/validation\ndata\n\nlive demo: mean\nof last 10 frames",
    fc="#fbfbfb", size=8)
arrow(ax, 9.75, 3.9, 10.3, 3.9); arrow(ax, 9.75, 1.1, 10.3, 1.1)
ax.plot([9.75, 9.95, 9.95, 9.75], [2.85, 2.85, 2.15, 2.15], color=C_COLOR, lw=1.2)
arrow(ax, 9.95, 2.5, 10.3, 2.5)
ax.text(9.97, 3.12, "average\n= fusion", fontsize=7, color=C_COLOR, ha="left")
ax.text(6.0, 4.42, "Gray LBP + SVM (baseline)", fontsize=8, color=C_GRAY)
ax.text(6.0, 0.45, "CNN", fontsize=8, color=C_CNN)
ax.text(10.3, 0.3, "Hybrid = average of colour\nand CNN scores (each rescaled\nso its threshold = 0.5)", fontsize=7, color=C_HYB)
ax.text(0.05, 0.1, "The same functions (src/features.py, src/cnn.py, src/texture_models.py) are used for training, evaluation and the app.",
        fontsize=8, color=TEXT2)
fig.tight_layout(); fig.savefig(FIG / "pipeline.png", dpi=200); plt.close(fig)

# ---------- 2. LBP / LPQ illustration ----------
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), gridspec_kw={"width_ratios": [1, 1, 1.35]})
vals = np.array([[60, 40, 55], [30, 50, 70], [20, 45, 65]])
for ax, title, show_bits in [(axes[0], "3x3 patch (grey values)", False),
                             (axes[1], "Threshold at centre (50)", True)]:
    ax.set(xlim=(0, 3), ylim=(0, 3), title=title); ax.axis("off"); ax.set_aspect("equal")
    for r in range(3):
        for c in range(3):
            v = vals[r, c]
            if show_bits:
                txt = "c" if (r, c) == (1, 1) else str(int(v >= 50))
                fc = "#ffffff" if (r, c) == (1, 1) else ("#ffe2cc" if v >= 50 else "#dde9f7")
            else:
                txt, fc = str(v), plt.cm.Greys(v / 110)
            ax.add_patch(plt.Rectangle((c, 2 - r), 1, 1, fc=fc, ec="#888888"))
            ax.text(c + 0.5, 2.5 - r, txt, ha="center", va="center", fontsize=13,
                    color="white" if (not show_bits and v > 58) else TEXT)
axes[1].text(1.5, -0.35, "bits read anticlockwise from the right\n(scikit-image order) -> one 8-bit code",
             ha="center", va="top", fontsize=8, color=TEXT2)
ax = axes[2]; ax.axis("off"); ax.set(xlim=(0, 1), ylim=(0, 1), title="What the codes describe")
rows = [("11111111", "0 switches", "flat area / dark spot"), ("00000000", "0 switches", "bright spot"),
        ("11110000", "2 switches", "edge"), ("11100000", "2 switches", "corner"),
        ("10000000", "2 switches", "line end"), ("10100101", "6 switches", "noise -> shared bin")]
for i, (code, sw, mean) in enumerate(rows):
    y = 0.88 - i * 0.15
    ax.text(0.0, y, code, family="monospace", fontsize=10)
    ax.text(0.37, y, sw, fontsize=9, color=TEXT2)
    ax.text(0.63, y, mean, fontsize=9)
ax.text(0.0, -0.05, "58 'uniform' patterns + 1 shared bin = 59-bin histogram per channel.\n"
        "LPQ: signs of the 7x7 local Fourier transform at 4 low frequencies\n-> 8 bits -> 256-bin histogram; blur leaves these signs unchanged.",
        fontsize=8, color=TEXT2, va="top")
fig.tight_layout(); fig.savefig(FIG / "lbp_lpq.png", dpi=200); plt.close(fig)

# ---------- 3. version history ----------
versions = ["v1\nbaseline", "v2\nJPEG fix", "v3\nlighting\naug.", "v4\n3 datasets\n128px+LPQ", "v5\nCNN on\nthe mix",
            "v6\nCNN: all\ndata + aug.\n+ hybrid", "v7\nCNN:\ndetail cap"]
nan = np.nan
celeb = {"Gray LBP": [28.7, 35.6, 34.9, 35.7, 35.7, 35.7, 35.7],
         "Colour model": [6.8, 25.1, 27.4, 25.3, 25.3, 25.3, 25.3],
         "CNN": [4.1, 8.5, 8.5, 8.5, 12.0, 9.1, 11.6],
         "Hybrid": [nan, nan, nan, nan, nan, 11.5, 12.0]}
cam = {"Gray LBP": [nan, 5, 6, 6, 6, 6, 6], "Colour model": [nan, 4, 7, 9, 9, 9, 9],
       "CNN": [nan, 6, 6, 6, 7, 8, 9], "Hybrid": [nan, nan, nan, nan, nan, 8, 9]}
cols = {"Gray LBP": C_GRAY, "Colour model": C_COLOR, "CNN": C_CNN, "Hybrid": C_HYB}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.4))
x = np.arange(len(versions))
for k, v in celeb.items():
    a1.plot(x, v, "o-", color=cols[k], lw=2, label=k)
    for xi, vi in zip(x, v):
        if not np.isnan(vi):
            below = k == "CNN" and xi >= 5
            a1.text(xi, vi + (-3.0 if below else 1.2), f"{vi:.1f}", ha="center", fontsize=7, color=cols[k])
a1.set_xticks(x, versions, fontsize=7); a1.set_ylabel("HTER on CelebA-Spoof test (%)  - lower is better")
a1.set_title("Dataset test error by version"); a1.grid(axis="y", color=GRID); a1.legend(frameon=False, fontsize=8)
a1.annotate("v1 numbers were inflated\nby a JPEG shortcut", xy=(0, 6.8), xytext=(0.55, 15), fontsize=8, color=TEXT2,
            arrowprops=dict(arrowstyle="->", color=TEXT2))
w = 0.2
for i, (k, v) in enumerate(cam.items()):
    a2.bar(x + (i - 1.5) * w, v, w, color=cols[k], label=k, edgecolor="white", zorder=3)
    for xi, vi in zip(x + (i - 1.5) * w, v):
        if not np.isnan(vi):
            a2.text(xi, vi + 0.15, f"{int(vi)}", ha="center", fontsize=7)
a2.text(0, 0.4, "own face\nalways\nSPOOF;\nclip set\nnot yet\nrecorded", ha="center", fontsize=7, color=TEXT2)
a2.set_xlim(-0.6, 6.6)
a2.set_xticks(x, versions, fontsize=7); a2.set_ylim(0, 12.5); a2.set_ylabel("webcam clips right (out of 11)")
a2.set_title("Webcam test (higher is better)"); a2.grid(axis="y", color=GRID, zorder=0); a2.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "version_history.png", dpi=200); plt.close(fig)

# ---------- 4. dataset composition ----------
fig, (a1, a3, a2) = plt.subplots(1, 3, figsize=(14, 3.6))
ds = ["CelebA-Spoof", "NUAA", "LCC-FASD"]
tr_real, tr_spoof = [970, 1359, 1548], [970, 1359, 1538]
cnn_real, cnn_spoof = [8000, 3194, 1548], [8000, 5535, 13366]
te_real, te_spoof = [2000, 1911, 387], [2000, 1974, 3331]
for ax, r, s, t in [(a1, tr_real, tr_spoof, "Texture models: training mix\n(7,744 faces; 25% / 35% / 40%)"),
                    (a3, cnn_real, cnn_spoof, "CNN (v6/v7): all training faces\n(39,643; sampled 25% / 35% / 40%)"),
                    (a2, te_real, te_spoof, "Test sets\n(11,603 faces, never trained on)")]:
    y = np.arange(3)
    ax.barh(y, r, color="#7fb3e6", label="real", edgecolor="white")
    ax.barh(y, s, left=r, color="#f2a679", label="spoof", edgecolor="white")
    for yi, ri, si in zip(y, r, s):
        ax.text(ri / 2, yi, f"{ri:,}", ha="center", va="center", fontsize=7.5)
        ax.text(ri + si / 2, yi, f"{si:,}", ha="center", va="center", fontsize=7.5)
    ax.set_yticks(y, ds); ax.invert_yaxis(); ax.set_title(t, fontsize=10); ax.grid(axis="x", color=GRID)
handles, labels_ = a1.get_legend_handles_labels()
fig.legend(handles, labels_, frameon=False, fontsize=9, loc="lower center", ncol=2)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(FIG / "datasets.png", dpi=200); plt.close(fig)

# ---------- 5. experiments on the webcam set (colour models) ----------
exps = ["CelebA only\n64px", "+NUAA\n64px", "+LCC\n64px", "+NUAA+LCC\n64px", "weighted mix\n64px",
        "weighted mix\n128px R=1,2", "mix 128px\nLPQ only", "mix 128px\nLBP+LPQ fusion"]
auc = [0.59, 0.68, 0.59, 0.66, 0.69, 0.83, 0.92, 0.90]
fig, ax = plt.subplots(figsize=(10, 3.6))
bars = ax.bar(range(len(exps)), auc, color=["#c9ced6"] * 5 + [C_COLOR] * 3, edgecolor="white", zorder=3)
for i, a in enumerate(auc):
    ax.text(i, a + 0.01, f"{a:.2f}", ha="center", fontsize=8.5)
ax.axhline(0.5, ls=":", color=TEXT2); ax.text(7.45, 0.505, "chance", fontsize=8, color=TEXT2, ha="right")
ax.set_xticks(range(len(exps)), exps, fontsize=7.5); ax.set_ylim(0.4, 1.0)
ax.set_ylabel("webcam AUC (colour model)"); ax.grid(axis="y", color=GRID, zorder=0)
ax.set_title("Quick experiments (3,000-6,000 training faces): what helped on the webcam set")
fig.tight_layout(); fig.savefig(FIG / "experiments.png", dpi=200); plt.close(fig)

# ---------- 6. webcam per-clip scores (final models) ----------
d = pd.read_csv(ROOT / "outputs" / "webcam_results.csv")
names = {"Gray LBP + SVM": "Gray LBP", "Color LBP + LPQ": "Colour LBP+LPQ", "CNN (MobileNetV3)": "CNN",
         "Hybrid (LBP+LPQ + CNN)": "Hybrid"}
d = d[d.model.isin(names)]
c = d.groupby(["kind", "lighting", "session", "model"]).agg(p=("p_spoof", "mean"), thr=("thr", "first")).reset_index()
labels = {"20261211_173800": "real - classroom (dim, backlit)", "20261211_152000": "real - room, good light",
          "20261221_141103": "real - home (moving, blurry)", "20261221_202425": "real - house #1",
          "20261221_202453": "real - house #2", "20261221_202531": "real - house, dark",
          "20261221_202747": "phone - own face, dark", "20261221_151456": "phone - own face, house",
          "20261221_202828": "phone - own face, normal", "20261221_202958": "phone - other person, dark",
          "20261221_202927": "phone - other person, normal"}
order = list(labels)
fig, ax = plt.subplots(figsize=(9.8, 4.6)); ax.axis("off")
cols_ = list(names)
ax.set(xlim=(0, 1 + len(cols_)), ylim=(0, len(order) + 1))
for j, m in enumerate(cols_):
    ax.text(1.5 + j, len(order) + 0.5, names[m], ha="center", va="center", fontweight="bold", fontsize=9)
for i, s in enumerate(order):
    y = len(order) - i - 0.5
    ax.text(0.95, y, labels[s], ha="right", va="center", fontsize=8.5)
    real = s in order[:6]
    for j, m in enumerate(cols_):
        r = c[(c.session == s) & (c.model == m)].iloc[0]
        said_spoof = r.p >= r.thr
        ok = said_spoof != real
        ax.add_patch(plt.Rectangle((1 + j + 0.04, y - 0.42), 0.92, 0.84, fc="#d8f3e3" if ok else "#fbd5d5", ec="white"))
        ax.text(1.5 + j, y, f"{'SPOOF' if said_spoof else 'REAL'}  {r.p:.2f}", ha="center", va="center", fontsize=8.5)
ax.plot([0.05, 1 + len(cols_)], [len(order) - 6, len(order) - 6], color=TEXT2, lw=0.8)
fig.text(0.5, 0.02, "Cell = clip verdict from the clip's average P(spoof) vs. the model's fixed threshold.  Green = right, red = wrong.",
         ha="center", fontsize=8, color=TEXT2)
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(FIG / "webcam_clips.png", dpi=200); plt.close(fig)

# ---------- 7. final test-set summary ----------
m = pd.read_csv(ROOT / "outputs" / "metrics.csv")
sets = ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD", ]
mods = [("Gray LBP + SVM", C_GRAY), ("Color LBP + LPQ", C_COLOR), ("CNN (MobileNetV3)", C_CNN),
        ("Hybrid (LBP+LPQ + CNN)", C_HYB)]
fig, ax = plt.subplots(figsize=(9, 3.6))
x = np.arange(len(sets)); w = 0.2
for i, (mn, col) in enumerate(mods):
    v = [m[(m.test_set == s) & (m.model == mn)].HTER.iloc[0] * 100 for s in sets]
    ax.bar(x + (i - 1.5) * w, v, w, color=col, label=mn.replace("Color", "Colour"), edgecolor="white", zorder=3)
    for xi, vi in zip(x + (i - 1.5) * w, v):
        ax.text(xi, vi + 0.6, f"{vi:.1f}", ha="center", fontsize=8)
ax.set_xticks(x, sets); ax.set_ylabel("HTER (%)  - lower is better"); ax.grid(axis="y", color=GRID, zorder=0)
ax.legend(frameon=False, fontsize=8); ax.set_title("Final models on the three test sets")
fig.tight_layout(); fig.savefig(FIG / "final_hter.png", dpi=200); plt.close(fig)
print("saved:", sorted(p.name for p in FIG.glob("*.png")))
