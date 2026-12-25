"""LBP + CNN hybrid: combines the main texture model and the CNN. Shared by evaluate.py,
eval_webcam.py AND the app, so every place scores a face exactly the same way.

How it works (late / score fusion):
  1. Each model gives P(spoof) and has its own threshold chosen during training
     (Color LBP + LPQ: cross-validation on training data; CNN: validation people).
     Their raw probabilities are not comparable (CNN threshold ~0.1, SVM ~0.6).
  2. spoof_score() rescales each probability so that the model's own threshold sits at 0.5
     (0 = surely real, 0.5 = on the fence, 1 = surely spoof).
  3. The hybrid score is the average of the two rescaled scores; SPOOF if it is >= 0.5.
Nothing new is trained and no threshold is tuned on test or webcam data.
Why: the texture model looks at fine print/screen texture, the CNN at larger patterns, so their
mistakes are partly different; averaging lets a confident model outvote an unsure one.
"""
import numpy as np

TEXTURE_PART = "Color LBP + LPQ"
CNN_PART = "CNN (MobileNetV3)"
HYBRID_NAME = "Hybrid (LBP+LPQ + CNN)"
HYBRID_THRESHOLD = 0.5


def spoof_score(p, thr):
    """Rescale P(spoof) so the model's threshold sits at 0.5 (piecewise linear, keeps the order).
    Works on a number or a numpy array."""
    p = np.asarray(p, dtype=float)
    out = np.where(p >= thr, 0.5 + 0.5 * (p - thr) / max(1 - thr, 1e-6), 0.5 * p / max(thr, 1e-6))
    return float(out) if out.ndim == 0 else out


def hybrid_score(p_texture, thr_texture, p_cnn, thr_cnn):
    """Hybrid P(spoof)-like score in [0, 1]; compare with HYBRID_THRESHOLD (0.5)."""
    return (spoof_score(p_texture, thr_texture) + spoof_score(p_cnn, thr_cnn)) / 2
