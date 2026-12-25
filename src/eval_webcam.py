"""Step 1 (measure): score every model on the webcam test set recorded with record_webcam.py.

For each clip (person / kind / lighting / session) it detects the face in every frame exactly
like the app does, and reports for each model:
  frame accuracy : % of frames with the right label (live -> REAL, phone/laptop/print -> SPOOF)
  clip verdict   : the label from averaging P(spoof) over the whole clip (what the smoothed app shows)
Then a summary per model: webcam FRR (real faces rejected) and FAR (spoofs accepted), per frame.

Models compared: the current ones in models/ (Gray LBP, Color LBP + LPQ and its two parts, CNN).
Webcam clips are a TEST set only: never used for training or for choosing thresholds.

Run:  python src/eval_webcam.py            (writes outputs/webcam_results.csv)
      python src/eval_webcam.py models/v5  (an older saved version; writes webcam_results_v5.csv)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from cnn import load_model, predict_spoof_prob
from features import FaceDetector, crop_face
from hybrid import CNN_PART, HYBRID_NAME, HYBRID_THRESHOLD, TEXTURE_PART, hybrid_score
from texture_models import load_texture_models

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "webcam_data", ROOT / "outputs"


def load_models(mdir):
    """name -> (function face_bgr -> P(spoof), threshold)."""
    models = {name: (m, m.threshold) for name, m in load_texture_models(mdir, include_parts=True).items()}
    cnn = load_model(mdir / "cnn_mobilenetv3.pt")
    models[CNN_PART] = (lambda f: predict_spoof_prob(cnn, f),
                        json.loads((mdir / "cnn_threshold.json").read_text())["threshold"])
    return models


def add_hybrid(df):
    """Hybrid rows from the texture + CNN rows of the same frames (src/hybrid.py)."""
    key = ["person", "kind", "lighting", "session", "frame"]
    t = df[df.model == TEXTURE_PART].set_index(key)
    c = df[df.model == CNN_PART].set_index(key)
    h = t.copy()
    h["p_spoof"] = hybrid_score(t.p_spoof.values, t.thr.iloc[0], c.loc[t.index].p_spoof.values, c.thr.iloc[0])
    h["model"], h["thr"] = HYBRID_NAME, HYBRID_THRESHOLD
    h["said_spoof"] = h.p_spoof >= HYBRID_THRESHOLD
    return pd.concat([df, h.reset_index()], ignore_index=True)


def main():
    clips = sorted({p.parent for p in DATA.glob("*/*/*/*/frame_*.png")})
    if not clips:
        raise SystemExit("No recordings in webcam_data/. Record some with src/record_webcam.py first.")

    mdir = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "models")   # e.g. models/v5 for the old version
    print("models from", mdir)
    models = load_models(mdir)
    det = FaceDetector()

    rows = []  # one row per frame and model
    for clip in clips:
        person, kind, lighting, session = clip.relative_to(DATA).parts
        n_face = 0
        for fp in sorted(clip.glob("frame_*.png")):
            img = cv2.imread(str(fp))
            box = det.detect(img)
            face = crop_face(img, box) if box is not None else None
            if face is None or face.size == 0:
                continue
            n_face += 1
            bright = float(cv2.cvtColor(face, cv2.COLOR_BGR2GRAY).mean())
            for name, (fn, thr) in models.items():
                p = float(fn(face))
                rows.append(dict(person=person, kind=kind, lighting=lighting, session=session,
                                 frame=fp.name, face_brightness=bright, model=name, p_spoof=p,
                                 thr=thr, is_spoof=kind != "live", said_spoof=p >= thr))
        print(f"{clip.relative_to(DATA)}: {n_face} frames with a face")

    df = add_hybrid(pd.DataFrame(rows))
    df["correct"] = df.is_spoof == df.said_spoof
    OUT.mkdir(exist_ok=True)
    out_name = "webcam_results.csv" if mdir == ROOT / "models" else f"webcam_results_{mdir.name}.csv"
    df.to_csv(OUT / out_name, index=False)
    pd.set_option("display.width", 250)

    clip_tab = (df.groupby(["kind", "lighting", "session", "model"])
                  .agg(frames=("correct", "size"), frame_acc=("correct", "mean"),
                       mean_p=("p_spoof", "mean"), thr=("thr", "first"), is_spoof=("is_spoof", "first"),
                       brightness=("face_brightness", "mean"))
                  .reset_index())
    clip_tab["clip_verdict"] = np.where(clip_tab.mean_p >= clip_tab.thr, "SPOOF", "REAL")
    clip_tab["clip_ok"] = (clip_tab.clip_verdict == "SPOOF") == clip_tab.is_spoof
    print("\nPER CLIP (frame_acc = % frames right; clip_verdict = smoothed label)")
    print(clip_tab.drop(columns=["is_spoof"]).round(2).to_string(index=False))

    summ = []
    for name, g in df.groupby("model", sort=False):
        live, spoof = g[~g.is_spoof], g[g.is_spoof]
        frr = live.said_spoof.mean() if len(live) else np.nan
        far = (~spoof.said_spoof).mean() if len(spoof) else np.nan
        c = clip_tab[clip_tab.model == name]
        summ.append(dict(model=name, FRR=frr, FAR=far, HTER=np.nanmean([frr, far]),
                         clips_right=f"{int(c.clip_ok.sum())}/{len(c)}"))
    print("\nSUMMARY per frame (FRR = real faces called spoof, FAR = spoofs called real; lower is better)")
    print(pd.DataFrame(summ).round(3).to_string(index=False))
    print(f"\nSaved outputs/{out_name} ({len(df)} rows)")


if __name__ == "__main__":
    main()
