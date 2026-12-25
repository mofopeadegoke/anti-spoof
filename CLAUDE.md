# Face Anti-Spoofing with LBP — Project Brief

## Who I am and how to work with me
- I'm a student (Computer Vision course). Deadline: **3 days**.
- Explain things in **simple words**. Briefly tell me what each script does and how to run it.
- Work **one step at a time**. Finish a step, run it, show me the output, then wait for me before starting the next one.
- My proposal is in this folder (`*.pdf`). Follow it.

## Goal
Build a classifier that labels a face image **real (live)** or **spoof** (print, paper mask, screen replay, 3D mask). Compare **three models**:
1. **Gray LBP + SVM** (baseline, from the proposal)
2. **Color LBP (YCbCr + HSV) + SVM** (main method, from the proposal)
3. **CNN**: a fine-tuned pretrained MobileNetV3 (deep learning, added as an extra comparison)

Then ship a **Gradio web app** with a **live webcam** demo where the user can switch between the three models.

LBP stays the core method of the project (it's the course algorithm). The CNN is an extra comparison against it.

## Scope
**In scope (everything in the proposal except 3D LBP):**
1. Face cropping and preprocessing (64×64; gray, YCbCr, HSV)
2. Grayscale LBP baseline
3. Color LBP (6 channels: Y, Cr, Cb, H, S, V; concatenated histograms)
4. SVM classifiers (one gray, one color)
5. CNN classifier (fine-tuned MobileNetV3, trained on a Colab GPU)
6. Evaluation: Accuracy, FAR, FRR, HTER, ROC curves (all three models on one plot)
7. Per-attack-type analysis (which spoof types are hardest), for all three models
8. Gradio web app with live webcam streaming, deployed to Hugging Face Spaces
9. Figures and tables for a report

**Out of scope:** 3D LBP / LBP-TOP (goes in the report as future work). The LBP + CNN hybrid is optional, only if there's time left at the end.

## Data (already downloaded, do not re-download)
A subset of CelebA-Spoof, unzipped into `data/`:
```
data/celeba/CelebA_Spoof/
  Data/train/<subject_id>/live/*.jpg (or .png) + *_BB.txt
  Data/train/<subject_id>/spoof/...
  Data/test/<subject_id>/live/...
  Data/test/<subject_id>/spoof/...
  metas/intra_test/train_label.json
  metas/intra_test/test_label.json
```
- About 16,000 train images (8k live + 8k spoof, 800 per spoof type) and about 4,000 test images (2k live + 2k spoof, 200 per type).
- **Only a subset of the images in the label files exists on disk.** Always keep only label entries whose image file actually exists.
- Label JSON: key = path like `Data/train/10000/live/019598.jpg` (relative to `data/celeba/CelebA_Spoof/`), value = list of 44 ints.
  - Index **40** = spoof type: 0 = live; 1 Photo, 2 Poster, 3 A4 (prints); 4 Face mask, 5 Upper-body mask, 6 Region mask (paper masks); 7 PC, 8 Pad, 9 Phone (screen replays); 10 3D mask.
  - Index **43** = live/spoof flag. Check its values against index 40 before relying on it. Use `spoof_type > 0` as the binary label.
- Use the **official train/test split** (train_label vs test_label). Test subjects don't appear in train. Never train on test data.
- Bounding boxes: `<image_name>_BB.txt` next to each image; first 4 values = x, y, w, h (5th = score). I believe the coordinates are relative to a **224×224** version of the image, so they must be scaled to the real image size: `x_real = x * img_w / 224`, etc. **Verify this** by saving ~20 crops to `outputs/crop_check/` and showing me before extracting all features. Clamp boxes to image borders.
- **License: non-commercial research only. Never upload or commit dataset images** (add `data/` to `.gitignore`, and keep it out of the HF Space).

## Method details
- **Crop:** use the BB box for the dataset. Use the OpenCV DNN face detector (or Haar cascade as a fallback) for the webcam/app.
- **Resize:** 64×64.
- **LBP:** `skimage.feature.local_binary_pattern(channel, P=8, R=1, method="nri_uniform")` → 59-bin histogram, normalised to sum to 1.
  - Gray features: 59 dims.
  - Color features: LBP on each of Y, Cr, Cb, H, S, V → 6 × 59 = 354 dims.
- **One shared module** (`src/features.py`) for crop → resize → color convert → LBP. **The app must use exactly the same functions as training.**
- **Classifier:** `Pipeline(StandardScaler, SVC(kernel="rbf", probability=True))`, with a small `GridSearchCV` over C ∈ {1, 10, 100} and gamma ∈ {"scale", 0.01}, cv=3, `n_jobs=-1`. Use only training data for the search.
- **Threshold:** pick the decision threshold on the training data (cross-validated predictions, at the equal-error point). Apply it unchanged to the test set.

## CNN (deep learning) details
- **Framework:** PyTorch + torchvision.
- **Model:** `torchvision.models.mobilenet_v3_large` with ImageNet pretrained weights. Replace the last layer with a 2-class output (live / spoof).
- **Where it trains:** Google Colab with a free GPU (T4). The notebook is `notebooks/train_cnn.ipynb`. It unzips `celeba_subset.zip` from my Google Drive (`/content/drive/MyDrive/celeba_subset.zip`) onto the Colab disk.
  - LBP training stays on my PC (CPU).
- **Input:** the same BB face crop as the LBP pipeline (same `crop_face` function from `src/features.py`, copied or imported into the notebook), resized to **224×224** RGB, with ImageNet normalisation. Pre-crop all faces once and cache them to speed up training.
- **Validation:** hold out ~10% of the *training subjects* (split by subject ID folder, not by image) as a validation set. Never use the test set for training or model choice.
- **Augmentation (train only):** random horizontal flip, small random resized crop (scale 0.85–1.0), slight brightness/contrast jitter.
  - **No hue/saturation jitter**: color cues matter for spoof detection.
- **Training:**
  - Loss: cross-entropy. Optimiser: AdamW, lr 1e-4 (weight decay 1e-4), cosine schedule.
  - Batch 64, about 8 epochs, mixed precision on the GPU.
  - Save the checkpoint with the lowest **validation HTER**.
  - Print train loss, validation accuracy and validation HTER each epoch, and save a training-curve plot → `outputs/cnn_training_curve.png`.
- **Threshold:** choose at the equal-error point on the validation set. Apply it unchanged to the test set.
- **Test predictions:** the notebook also runs on the test set and saves `outputs/cnn_test_scores.csv` (path, spoof_type, spoof_probability), so `evaluate.py` can compare all 3 models on the same images.
- **Outputs to download to my PC:** `models/cnn_mobilenetv3.pt` (state_dict), `models/cnn_threshold.json`, `outputs/cnn_test_scores.csv`, `outputs/cnn_training_curve.png`.
- **The app runs the CNN on CPU.** Use `torch.no_grad()`, load the model once, and process every 2nd–3rd frame if needed.

## Evaluation (on the test set, for all three models: gray LBP, color LBP, CNN)
Treat **live** as the genuine class.
- **Accuracy**
- **FAR** = spoofs accepted as live / all spoofs
- **FRR** = live faces rejected as spoof / all live faces
- **HTER** = (FAR + FRR) / 2
- **ROC curve**: all three models on one plot, with AUC values → `outputs/roc.png`
- **Per-attack table**: FAR for each spoof type 1–10 and for each group (prints 1–3, paper masks 4–6, screens 7–9, 3D mask 10), for all three models → `outputs/per_attack.csv` and a grouped bar chart
- **Speed**: average time per face for each model on my CPU (matters for the live demo) → in `metrics.csv`
- Save the summary metrics → `outputs/metrics.csv`, and print a clean table

## Project layout
```
anti-spoof/
  CLAUDE.md
  data/                  # dataset (git-ignored)
  features/              # cached .npy feature arrays
  models/                # gray_svm.joblib, color_svm.joblib, thresholds.json,
                         # cnn_mobilenetv3.pt, cnn_threshold.json
  notebooks/
    train_cnn.ipynb      # CNN training, run in Google Colab (GPU)
  outputs/               # plots, csv tables, crop_check/, cnn_test_scores.csv
  src/
    features.py          # crop, preprocess, gray/color LBP (shared with app)
    make_subset.py       # builds data/subset.csv: path, split, label, spoof_type
    extract_features.py  # crops faces + LBP → features/*.npy (cache; skip if exists)
    train.py             # grid search + fit both SVMs, save models + thresholds
    cnn.py               # build MobileNetV3, load weights, predict one face (shared with app)
    evaluate.py          # metrics, ROC, per-attack table and chart (all 3 models)
  app.py                 # Gradio app
  requirements.txt
```

## Order of work (one step at a time)
1. `make_subset.py` → print counts per split and spoof type
2. `features.py` + crop check → show me 20 sample crops
3. `extract_features.py` → print feature shapes and time taken
4. `train.py` → print best params and CV score for each model
5. `notebooks/train_cnn.ipynb` + `src/cnn.py` → I run the notebook in Colab and download the outputs
6. `evaluate.py` → print the metrics table for all 3 models, save plots
7. `app.py` → test locally with webcam
8. Deploy to Hugging Face Spaces

## Web app (Gradio)
- Tab 1 "Live demo": **streaming webcam input**. For each frame: detect the face → same preprocessing + LBP → SVM → draw a box with a **REAL / SPOOF** label and confidence on the frame.
  - Process every frame, or every 2nd–3rd frame if it's slow.
  - **Smooth** predictions by averaging the spoof probability over the last ~10 frames before showing the label.
  - Show "No face detected" when there's no face.
- A dropdown to switch between the **Gray LBP**, **Color LBP** and **CNN** models.
- Optionally, a "Compare all" mode that shows all three predictions side by side for the current frame.
- Tab 2 "Upload image": the same prediction on an uploaded photo.
- Tab 3 "Results": show `roc.png`, the metrics table and the per-attack chart.
- Load models once at startup. Keep it fast on CPU.

## Deployment
- Hugging Face Spaces (Gradio SDK, free CPU). Upload: `app.py`, `src/features.py`, `src/cnn.py`, `models/`, `outputs/` figures, `requirements.txt`, and the face detector files if needed.
- **No dataset images.**
- Pin versions in `requirements.txt` (`opencv-python-headless` for the Space; CPU build of torch).

## Environment
- My PC: Python 3.10/3.11, CPU only. Used for LBP training, evaluation and the app.
- Google Colab (GPU): used only to train the CNN.
- Packages: opencv-python, scikit-image, scikit-learn, numpy, pandas, matplotlib, joblib, gradio, torch, torchvision.
- Fix `random_state=42` everywhere for reproducibility.