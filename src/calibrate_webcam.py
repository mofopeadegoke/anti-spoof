"""Step 2: choose a webcam decision threshold per model, on CALIBRATION clips only, and check it
on separate TEST clips.

Why: on the webcam every model's P(spoof) is pushed up (the camera looks unlike CelebA-Spoof),
so the dataset threshold rejects real faces. The models still rank real faces below spoofs, so a
threshold chosen for this camera can separate them. Models are NOT retrained.

Uses the per-frame scores in outputs/webcam_results.csv (run src/eval_webcam.py first).
Clips are split by SESSION (a whole clip is either calibration or test, never both):
TEST_SESSIONS below are test; every other clip is calibration.

Threshold rule: the value with the lowest HTER (mean of FRR and FAR) on the calibration frames;
when several values tie, the middle of the tied range (largest safety margin).

Saves models/webcam_thresholds.json (models in models/ only) and prints, for the TEST clips,
dataset threshold vs webcam threshold: per-frame FRR / FAR / HTER and the smoothed result
(average of the last 10 frames, like the app).

Run:  python src/eval_webcam.py   then   python src/calibrate_webcam.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, MODELS = ROOT / "outputs", ROOT / "models"
SMOOTH = 10

TEST_SESSIONS = {
    "20261221_202453",  # me / live / house (normal, 2nd clip)
    "20261221_202531",  # me / live / house (dark)
    "20261211_173800",  # me / live / classroom
    "20261221_202747",  # me / phone / dark
    "20261221_202927",  # someone / phone / normal
}


def rates(y_spoof, said_spoof):
    frr = said_spoof[~y_spoof].mean() if (~y_spoof).any() else np.nan
    far = (~said_spoof[y_spoof]).mean() if y_spoof.any() else np.nan
    return frr, far, np.nanmean([frr, far])


def pick_threshold(y_spoof, p):
    grid = np.round(np.arange(0.0, 1.0001, 0.005), 3)
    hter = np.array([rates(y_spoof, p >= t)[2] for t in grid])
    best = grid[np.isclose(hter, hter.min())]
    return float(np.median(best)), float(hter.min())


def smoothed(df, thr):
    """Per frame: label from the mean P(spoof) of the last SMOOTH frames of the same clip."""
    d = df.sort_values(["session", "frame"])
    avg = d.groupby("session").p_spoof.transform(lambda s: s.rolling(SMOOTH, min_periods=1).mean())
    return avg.reindex(df.index) >= thr


def main():
    df = pd.read_csv(OUT / "webcam_results.csv", dtype={"session": str})
    df["test"] = df.session.isin(TEST_SESSIONS)
    for part in (False, True):
        clips = df[df.test == part].drop_duplicates("session")
        print(("TEST" if part else "CALIBRATION") + " clips:",
              ", ".join(f"{r.person}/{r.kind}/{r.lighting}" for r in clips.itertuples()))

    rows, chosen = [], {}
    for name, g in df.groupby("model", sort=False):
        cal, test = g[~g.test], g[g.test].copy()
        thr_web, cal_hter = pick_threshold(cal.is_spoof.values, cal.p_spoof.values)
        thr_data = float(g.thr.iloc[0])
        if name.endswith("(now)"):
            chosen[name] = thr_web
        for label, thr in [("dataset", thr_data), ("webcam", thr_web)]:
            y = test.is_spoof.values
            frr, far, hter = rates(y, test.p_spoof.values >= thr)
            sfrr, sfar, shter = rates(y, smoothed(test, thr).values)
            rows.append(dict(model=name, threshold=f"{label} {thr:.3f}", cal_HTER=cal_hter if label == "webcam" else np.nan,
                             test_FRR=frr, test_FAR=far, test_HTER=hter,
                             smoothed_FRR=sfrr, smoothed_FAR=sfar, smoothed_HTER=shter))

    pd.set_option("display.width", 250)
    print("\nTEST clips (FRR = real face called spoof, FAR = spoof called real; lower is better)")
    print(pd.DataFrame(rows).round(3).to_string(index=False))

    key = {"Gray LBP (now)": "gray", "Color LBP (now)": "color", "CNN (now)": "cnn"}
    out = {key[k]: v for k, v in chosen.items() if k in key}
    out["note"] = ("webcam (live tab) thresholds, chosen on calibration clips by calibrate_webcam.py; "
                   "predict SPOOF if P(spoof) >= threshold")
    (MODELS / "webcam_thresholds.json").write_text(json.dumps(out, indent=2))
    print("\nSaved models/webcam_thresholds.json:", {k: v for k, v in out.items() if k != "note"})


if __name__ == "__main__":
    main()
