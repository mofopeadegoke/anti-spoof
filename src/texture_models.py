"""Shared loading + scoring of the texture (LBP / LPQ) + SVM models. Used by evaluate.py,
eval_webcam.py AND the app, so every place scores a face exactly the same way.

Models (each = a list of SVM parts; P(spoof) = average of the parts' probabilities):
  "Gray LBP + SVM"   : gray_lbp                (baseline from the proposal)
  "Color LBP + LPQ"  : color_lbp + color_lpq   (main model, score fusion)
Parts on their own (for the report, to show that fusion helps):
  "Color LBP only"   : color_lbp
  "Color LPQ only"   : color_lpq
Thresholds come from models/thresholds.json (chosen on training data only, see train.py).
"""
import json
from pathlib import Path

import joblib
import numpy as np

from features import EXTRACTORS

MAIN = {"Gray LBP + SVM": (["gray_lbp"], "gray_lbp"),
        "Color LBP + LPQ": (["color_lbp", "color_lpq"], "fusion")}
PARTS = {"Color LBP only": (["color_lbp"], "color_lbp"),
         "Color LPQ only": (["color_lpq"], "color_lpq")}


class TextureModel:
    def __init__(self, svms, kinds, threshold):
        self.svms, self.kinds, self.threshold = svms, kinds, threshold

    def prob_from_features(self, feats):
        """feats: dict kind -> (N, d) array  ->  P(spoof) for each row (N,)."""
        return np.mean([self.svms[k].predict_proba(feats[k])[:, 1] for k in self.kinds], axis=0)

    def __call__(self, face_bgr):
        """P(spoof) for one BGR face crop (any size)."""
        return float(self.prob_from_features({k: EXTRACTORS[k](face_bgr)[None] for k in self.kinds})[0])


def load_texture_models(models_dir, include_parts=False, skip_missing=False):
    """name -> TextureModel. skip_missing: leave out models whose .joblib files are not there."""
    models_dir = Path(models_dir)
    specs = {**MAIN, **(PARTS if include_parts else {})}
    if skip_missing:
        specs = {n: v for n, v in specs.items() if all((models_dir / f"{k}_svm.joblib").exists() for k in v[0])}
        if not specs:
            return {}
    thr = json.loads((models_dir / "thresholds.json").read_text())
    kinds = {k for ks, _ in specs.values() for k in ks}
    svms = {k: joblib.load(models_dir / f"{k}_svm.joblib") for k in kinds}
    return {name: TextureModel(svms, ks, thr[key]["threshold"]) for name, (ks, key) in specs.items()}
