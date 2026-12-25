"""Step 4: train the texture + SVM models on the TRAINING set only (features/train_*.npy).

Three SVMs, one per feature set: gray_lbp (baseline), color_lbp, color_lpq. For each:
  1. GridSearchCV over C in {1, 10, 100}, gamma in {"scale", 0.01}, 3 folds grouped by person
     (a person never appears in both the fitting and the checking part of a fold). Score: ROC AUC.
  2. Cross-validated spoof probabilities on the training set with the best params
     -> threshold at the equal-error point (FAR = FRR).
  3. Fit the final model on all training data and save it.
Then the FUSION model "Color LBP + LPQ": P(spoof) = average of the color_lbp and color_lpq
probabilities. Its threshold comes from the average of their cross-validated probabilities
(same folds), so it also uses training data only.

Saves: models/{gray_lbp,color_lbp,color_lpq}_svm.joblib, models/thresholds.json,
       features/train_cv_probs.csv (cross-validated probabilities, for the report)
Run:   python -u src/train.py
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
KINDS = ["gray_lbp", "color_lbp", "color_lpq"]
FUSION = ("color_lbp", "color_lpq")


def make_pipeline(probability):
    return Pipeline([("scaler", StandardScaler()),
                     ("svm", SVC(kernel="rbf", probability=probability, random_state=SEED))])


def eer_threshold(y, spoof_prob):
    """Threshold on P(spoof) where FAR (spoof accepted) = FRR (live rejected)."""
    fpr, tpr, thr = roc_curve(y, spoof_prob)   # positive class = spoof
    far, frr = 1 - tpr, fpr                    # FAR: spoof called live; FRR: live called spoof
    i = np.argmin(np.abs(far - frr))
    return float(thr[i]), float(far[i]), float(frr[i])


def report_threshold(name, y, p):
    thr, far, frr = eer_threshold(y, p)
    acc = ((p >= thr).astype(int) == y).mean()
    print(f"{name}: CV AUC={roc_auc_score(y, p):.4f}  threshold (EER point) = {thr:.4f}  "
          f"CV FAR={far:.4f} FRR={frr:.4f} HTER={(far + frr) / 2:.4f} Acc={acc:.4f}")
    return thr, (far + frr) / 2


def main():
    MODELS.mkdir(exist_ok=True)
    meta = pd.read_csv(FEAT / "train_meta.csv")
    y, groups = meta.label.values, meta.group.values
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    print(f"Training set: {len(y)} faces ({(y == 0).sum()} real, {(y == 1).sum()} spoof), "
          f"{len(np.unique(groups))} people/groups")
    print(meta.groupby(["dataset", "label"]).size().unstack().rename(columns={0: "real", 1: "spoof"}).to_string())
    thresholds, cv_probs = {}, {}

    for kind in KINDS:
        X = np.load(FEAT / f"train_{kind}.npy")
        print(f"\n===== {kind}  X={X.shape} =====", flush=True)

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
        print(f"best params: {best}   best CV AUC: {grid.best_score_:.4f}", flush=True)

        # 2. threshold from cross-validated probabilities (training data only)
        model = make_pipeline(True).set_params(**grid.best_params_)
        t0 = time.time()
        p = cross_val_predict(model, X, y, groups=groups, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
        print(f"CV probabilities: {time.time() - t0:.0f}s")
        thr, hter = report_threshold(kind, y, p)
        cv_probs[kind] = p

        # 3. final fit on all training data
        t0 = time.time()
        model.fit(X, y)
        joblib.dump(model, MODELS / f"{kind}_svm.joblib")
        print(f"final fit: {time.time() - t0:.0f}s  -> models/{kind}_svm.joblib  "
              f"({model.named_steps['svm'].n_support_.sum()} support vectors)", flush=True)
        thresholds[kind] = {"threshold": thr, "best_params": best, "cv_auc": float(grid.best_score_),
                            "cv_hter": hter, "note": "predict SPOOF if P(spoof) >= threshold"}

    # 4. fusion: average of the two color models' probabilities
    print("\n===== fusion: average of color_lbp and color_lpq =====")
    p = np.mean([cv_probs[k] for k in FUSION], axis=0)
    thr, hter = report_threshold("fusion", y, p)
    cv_probs["fusion"] = p
    thresholds["fusion"] = {"threshold": thr, "members": list(FUSION), "cv_hter": hter,
                            "cv_auc": float(roc_auc_score(y, p)),
                            "note": "P(spoof) = mean of the members' P(spoof); SPOOF if >= threshold"}

    (MODELS / "thresholds.json").write_text(json.dumps(thresholds, indent=2))
    pd.DataFrame({"path": meta.path, "dataset": meta.dataset, "label": y, **cv_probs}).to_csv(
        FEAT / "train_cv_probs.csv", index=False)
    print("\nSaved models/thresholds.json and features/train_cv_probs.csv")


if __name__ == "__main__":
    main()
