# Face Anti-Spoofing with Colour Texture Descriptors and a Lightweight CNN

Computer Vision course project, MSc Software Engineering, Cyprus International University
(student number 22606647).

The project labels a face **real (live)** or **spoof** (printed photo, poster, paper mask, screen
replay, 3D mask) from an ordinary webcam, comparing four models:

| Model | CelebA-Spoof HTER | NUAA HTER | LCC-FASD HTER |
|---|---|---|---|
| Grey LBP + SVM (baseline) | 35.7% | 18.7% | 24.0% |
| Colour LBP + LPQ (YCbCr + HSV) + SVM | 25.3% | 5.4% | 12.7% |
| MobileNetV3 CNN | **11.6%** | 3.8% | **7.3%** |
| Hybrid (colour texture + CNN) | 12.0% | **0.4%** | 7.5% |

A Gradio app runs all four models live on a CPU.

## Run the app
Python 3.10 or 3.11:
```
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:7860. A clone of this repository already contains the trained models. The
small app package (`22606647_Face_Anti-Spoofing_App.zip`, in the release) leaves them out: on its
first run it downloads them (about 92 MB) from the [models-v7 release](../../releases/tag/models-v7)
and checks their SHA-256.

## Repository layout
- `app.py`: the Gradio app (live webcam, upload, results)
- `src/`: shared feature code (`features.py`), models (`texture_models.py`, `cnn.py`, `hybrid.py`),
  data lists, feature extraction, training (`train.py`, `train_cnn.py`) and evaluation (`evaluate.py`, `eval_webcam.py`)
- `tests/`: pytest suite with requirement traceability (`tests/README.md`)
- `models/`: trained models, decision thresholds and the YuNet face detector
- `outputs/`: metrics, per-attack tables, figures and logs
- `docs/`: report, presentation and the scripts that build them

## Tests
```
python -m pytest
```

## Data and licence
The datasets (CelebA-Spoof, NUAA, LCC-FASD) are **not included**; they are licensed for
non-commercial research only. The trained models are derived from them and are shared for
**non-commercial research and education only**.
