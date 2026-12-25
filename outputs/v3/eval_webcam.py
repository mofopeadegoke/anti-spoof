"""Step 1 (measure): score every model on the webcam test set recorded with record_webcam.py.

For each clip (person / kind / lighting / session) it detects the face in every frame exactly
like the app does, and reports for each model:
  frame accuracy : % of frames with the right label (live -> REAL, phone/laptop/print -> SPOOF)
  clip verdict   : the label from averaging P(spoof) over the whole clip (what the smoothed app shows)
Then a summary per model: webcam FRR (real faces rejected) and FAR (spoofs accepted), per frame.

Models compared: the current ones in models/, plus every backup folder given with --also
(default: models/v2, the versions before the lighting work).

Run:  python src/eval_webcam.py            (writes outputs/webcam_results.csv)
"""
import argparse
import json
from pathlib import Path

import cv2
import joblib
import numpy as np
import pandas as pd

from cnn import load_model, predict_spoof_prob
from features import FaceDetector, color_lbp, crop_face, gray_lbp

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "webcam_data", ROOT / "outputs"


def load_models(mdir, tag):
    """name -> (function face_bgr -> P(spoof), threshold) for the models found in mdir."""
    models = {}
    thr = json.loads((mdir / "thresholds.json").read_text())
    for kind, fn in [("gray", gray_lbp), ("color", color_lbp)]:
        svm = joblib.load(mdir / f"{kind}_svm.joblib")
        models[f"{kind.title()} LBP {tag}"] = (
            lambda f, svm=svm, fn=fn: svm.predict_proba(fn(f)[None])[0, 1], thr[kind]["threshold"])
    if (mdir / "cnn_mobilenetv3.pt").exists():
        cnn = load_model(mdir / "cnn_mobilenetv3.pt")
        models[f"CNN {tag}"] = (lambda f, cnn=cnn: predict_spoof_prob(cnn, f),
                                json.loads((mdir / "cnn_threshold.json").read_text())["threshold"])
    return models


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--also", nargs="*", default=["models/v2"])
    a = ap.parse_args()
    clips = sorted({p.parent for p in DATA.glob("*/*/*/*/frame_*.png")})
    if not clips:
        raise SystemExit("No recordings in webcam_data/. Record some with src/record_webcam.py first.")

    models = load_models(ROOT / "models", "(now)")
    for d in a.also:
        models.update(load_models(ROOT / d, f"({Path(d).name})"))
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

    df = pd.DataFrame(rows)
    df["correct"] = df.is_spoof == df.said_spoof
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "webcam_results.csv", index=False)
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
    print(f"\nSaved outputs/webcam_results.csv ({len(df)} rows)")


if __name__ == "__main__":
    main()
