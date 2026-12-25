# Tests and requirement traceability

Run all tests (about 20 s on a laptop CPU):

```
python -m pytest                       # all tests
python -m pytest --cov --cov-report=term   # with code coverage
```

The tests never use dataset or webcam images: faces are synthetic. The one test marked
`needs_data` runs only when the git-ignored `data/` folder is present (on the author's PC).

## Requirements and the tests that verify them

| ID | Requirement (proposal / project brief) | How it is verified | Tests |
|---|---|---|---|
| FR1 | Label a face REAL or SPOOF with a fixed threshold | Verdict rule and confidence for given scores | `test_app.py::test_verdict_uses_the_fixed_threshold` |
| FR2 | Grey LBP (P=8, nri_uniform, radii 1, 2) | 118 values, each histogram sums to 1, any input size | `test_features.py` (FR2) |
| FR3 | Colour LBP on Y, Cr, Cb, H, S, V | 708 values; channels equal OpenCV YCrCb and HSV | `test_features.py` (FR3) |
| FR4 | Colour LPQ (extension) | 1,536 values; less sensitive to blur than LBP | `test_features.py` (FR4) |
| FR5 | SVMs: StandardScaler + RBF SVC; colour = mean of LBP and LPQ | Models load, pipeline steps, fusion = mean | `test_models.py` (FR5) |
| FR6 | CNN: MobileNetV3 with 2 outputs, detail cap | Output layer, valid deterministic probability, detail cap blurs | `test_models.py` (FR6) |
| FR7 | Hybrid of colour texture and CNN | Threshold maps to 0.5, order kept, agreement and outvoting | `test_models.py` (FR7) |
| FR8 | Gradio app: webcam, 4 models + compare all, 10-frame smoothing, "No face detected", upload, results tab | App functions called directly with synthetic frames | `test_app.py`, `test_features.py::test_face_detector_returns_none_without_a_face` |
| FR9 | Accuracy, FAR, FRR, HTER, TPR, FPR, PPV, AUC, ROC, confusion matrices | FAR/FRR and EER functions on known inputs; metrics.csv complete and consistent (HTER = mean of FAR and FRR, counts add up); plots exist | `test_requirements.py` (FR9) |
| FR10 | FAR per attack type 1-10 and per group, all models | per_attack.csv content | `test_requirements.py::test_per_attack_table_has_types_1_to_10_and_groups` |
| DR1 | Crop with the dataset box, scaled from 224x224, clamped | Worked example and 4 clamping cases | `test_features.py` (DR1) |
| DR2 | JPEG normalisation: quality 40-80 in training, 60 at test | Range, reproducibility, round trip | `test_features.py` (DR2) |
| NFR1 | Licence: never commit or upload dataset or webcam images | .gitignore entries; no image tracked by git outside the result figures | `test_requirements.py` (NFR1) |
| NFR2 | The app uses exactly the same functions as training | One-pass extractor = separate extractors; CNN app path = training path, pixel for pixel | `test_features.py`, `test_models.py` (NFR2) |
| NFR3 | No test data in training or threshold choice | train.py opens only training files; thresholds come from CV / validation; official splits checked | `test_models.py`, `test_requirements.py` (NFR3) |
| NFR4 | Fast enough on a CPU for a live demo | Recorded time per face < 100 ms; live timing < 0.5 s | `test_requirements.py` (NFR4) |
| NFR5 | Reproducible: seed 42 | Seed present in training and feature code | `test_requirements.py::test_seed_42_everywhere` |
| NFR6 | App package under 20 MB; models downloaded once and verified | Download checksums equal the evaluated models; a corrupted download is rejected and removed; missing models are skipped | `test_models.py` (NFR6, FR8) |

Model quality on the test sets (HTER, per-attack FAR) and on the webcam clips is verified by
`src/evaluate.py` and `src/eval_webcam.py`; the tests check that their outputs are complete and
consistent, not the numbers themselves.

## Code coverage (57 tests)

| Module | Role | Coverage |
|---|---|---|
| `src/hybrid.py` | hybrid score | 100% |
| `src/texture_models.py` | load and run the SVMs | 100% |
| `src/cnn.py` | CNN model and preprocessing | 95% |
| `app.py` | Gradio app | 94% |
| `src/features.py` | crop, detector, JPEG, LBP, LPQ | 76% (not covered: training-only lighting augmentation, Haar fallback) |
| **Code the app runs (5 modules above)** | | **88%** |
| `src/train.py`, `src/evaluate.py` | offline training / evaluation | 36% / 20% (key functions unit-tested; full runs checked through their outputs) |
| Other offline scripts (`make_subset`, `make_mix`, `extract_features`, `train_cnn`, calibration, recording) | run once, by hand | 0% |
| **Whole project** | | **31%** |

## Known data issue found by the tests

The official splits are almost, but not perfectly, person-disjoint: CelebA-Spoof has 2 subject
ids in both train and test (3 test images) and LCC-FASD's official lists put frames of 3 YouTube
videos in both (46 test images). Removing those 49 of 11,603 test images changes HTER by at most
0.5 points (LCC-FASD colour model 12.7% -> 13.2%, CNN 7.3% -> 7.7%) and changes no ranking.
