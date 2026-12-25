"""Step 4: train the two LBP + SVM models (gray and color) on the TRAINING set only.

For each feature type:
  1. GridSearchCV over C in {1, 10, 100}, gamma in {"scale", 0.01}, 3 folds grouped by subject
     (a person never appears in both the fitting and the checking part of a fold). Score: ROC AUC.
  2. Cross-validated spoof probabilities on the training set with the best params
     -> pick the threshold at the equal-error point (FAR = FRR).
  3. Fit the final model on all training data and save it.

Training data = the clean training features PLUS one lighting-augmented copy of every image
(features/train_aug_*.npy, see extract_features.py), so the models stop treating dim / grainy /
cool-lit real faces as spoofs. The copy keeps its image's subject, so grouped folds stay clean.

Saves: models/gray_svm.joblib, models/color_svm.joblib, models/thresholds.json
Run:   python src/train.py
"""
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
FEAT, MODELS = ROOT / "features", ROOT / "models"
SEED = 42


def make_pipeline(probability):
    return Pipeline([("scaler", StandardScaler()),
                     ("svm", SVC(kernel="rbf", probability=probability, random_state=SEED))])


def eer_threshold(y, spoof_prob):
    """Threshold on P(spoof) where FAR (spoof accepted) = FRR (live rejected)."""
    fpr, tpr, thr = roc_curve(y, spoof_prob)   # positive class = spoof
    far, frr = 1 - tpr, fpr                    # FAR: spoof called live; FRR: live called spoof
    i = np.argmin(np.abs(far - frr))
    return float(thr[i]), float(far[i]), float(frr[i])


def main():
    MODELS.mkdir(exist_ok=True)
    meta = pd.read_csv(FEAT / "train_meta.csv", dtype={"subject": str})
    y0, groups0 = meta.label.values, meta.subject.values
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    thresholds = {}

    for kind in ["gray", "color"]:
        X = np.load(FEAT / f"train_{kind}.npy")
        aug = FEAT / f"train_aug_{kind}.npy"
        if aug.exists():
            X = np.vstack([X, np.load(aug)])
            y, groups = np.concatenate([y0, y0]), np.concatenate([groups0, groups0])
        else:
            print("WARNING: no augmented features found, training on clean images only")
            y, groups = y0, groups0
        print(f"\n===== {kind.upper()} LBP  X={X.shape} =====")

        # 1. grid search (probability=False here: much faster, AUC uses decision_function)
        t0 = time.time()
        grid = GridSearchCV(make_pipeline(False),
                            {"svm__C": [1, 10, 100], "svm__gamma": ["scale", 0.01]},
                            cv=cv, scoring="roc_auc", n_jobs=-1)
        grid.fit(X, y, groups=groups)
        print(f"grid search: {time.time() - t0:.0f}s")
        res = pd.DataFrame(grid.cv_results_)
        for _, r in res.sort_values("rank_test_score").iterrows():
            print(f"  C={r.param_svm__C:<4} gamma={str(r.param_svm__gamma):<6} "
                  f"CV AUC={r.mean_test_score:.4f} (+/- {r.std_test_score:.4f})")
        best = {k.replace("svm__", ""): v for k, v in grid.best_params_.items()}
        print(f"best params: {best}   best CV AUC: {grid.best_score_:.4f}")

        # 2. threshold from cross-validated probabilities (training data only)
        model = make_pipeline(True).set_params(**grid.best_params_)
        t0 = time.time()
        p = cross_val_predict(model, X, y, groups=groups, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
        thr, far, frr = eer_threshold(y, p)
        acc = ((p >= thr).astype(int) == y).mean()
        print(f"CV probabilities: {time.time() - t0:.0f}s   AUC={roc_auc_score(y, p):.4f}")
        print(f"threshold (EER point) = {thr:.4f}   CV FAR={far:.4f} FRR={frr:.4f} "
              f"HTER={(far + frr) / 2:.4f} Acc={acc:.4f}")

        # 3. final fit on all training data
        t0 = time.time()
        model.fit(X, y)
        joblib.dump(model, MODELS / f"{kind}_svm.joblib")
        print(f"final fit: {time.time() - t0:.0f}s  -> models/{kind}_svm.joblib  "
              f"({model.named_steps['svm'].n_support_.sum()} support vectors)")

        thresholds[kind] = {"threshold": thr, "best_params": best, "cv_auc": float(grid.best_score_),
                            "cv_hter": (far + frr) / 2,
                            "note": "predict SPOOF if P(spoof) >= threshold"}

    (MODELS / "thresholds.json").write_text(json.dumps(thresholds, indent=2))
    print("\nSaved models/thresholds.json")


if __name__ == "__main__":
    main()
