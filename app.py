"""Face anti-spoofing web app (Gradio).

Tab 1  Live demo     : webcam stream -> detect face -> model -> REAL / SPOOF box on the frame
                      models: Gray LBP, Color LBP + LPQ, CNN, and the LBP + CNN hybrid
Tab 2  Upload image  : same prediction on one photo
Tab 3  Results       : ROC curve, metrics table, per-attack chart from evaluate.py

Every model uses exactly the same preprocessing as training (src/features.py, src/cnn.py).

Run:  python app.py     then open http://127.0.0.1:7860
"""
import json
import os
import sys
import time
from collections import deque
from pathlib import Path

import cv2
import gradio as gr
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from cnn import load_model, predict_spoof_prob  # noqa: E402
from download_models import ensure_models  # noqa: E402
from features import FaceDetector, crop_face  # noqa: E402
from hybrid import CNN_PART, HYBRID_NAME, HYBRID_THRESHOLD, TEXTURE_PART, hybrid_score, spoof_score  # noqa: E402
from texture_models import load_texture_models  # noqa: E402

MODELS, OUTPUTS = ROOT / "models", ROOT / "outputs"
SMOOTH_FRAMES = 10
COMPARE_ALL = "Compare all"

# ---------- load everything once at startup ----------
torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
detector = FaceDetector()
try:
    ensure_models(MODELS)   # first run: download the model files from the GitHub release
except Exception as e:  # noqa: BLE001  (offline etc.: run with whatever models are present)
    print(f"Could not download the models ({e}). Starting with the models found in {MODELS}.")
_texture = load_texture_models(MODELS, skip_missing=True)   # Gray LBP + SVM, Color LBP + LPQ (same code as training)

# name -> (function face_bgr -> P(spoof), decision threshold chosen during training)
# Only models whose files are in models/ are offered, so a smaller package can ship fewer models.
MODEL_FNS = {name: (m, m.threshold) for name, m in _texture.items()}
if (MODELS / "cnn_mobilenetv3.pt").exists():
    _cnn = load_model(MODELS / "cnn_mobilenetv3.pt")
    MODEL_FNS[CNN_PART] = (lambda f: predict_spoof_prob(_cnn, f),
                           json.loads((MODELS / "cnn_threshold.json").read_text())["threshold"])
# 4th model: LBP + CNN hybrid (src/hybrid.py), the average of the two rescaled scores
if TEXTURE_PART in MODEL_FNS and CNN_PART in MODEL_FNS:
    MODEL_FNS[HYBRID_NAME] = (lambda f: hybrid_score(cached(TEXTURE_PART, f), MODEL_FNS[TEXTURE_PART][1],
                                                     cached(CNN_PART, f), MODEL_FNS[CNN_PART][1]),
                              HYBRID_THRESHOLD)
if not MODEL_FNS:
    raise SystemExit(f"No model files found in {MODELS}")
MODEL_NAMES = list(MODEL_FNS)


# ---------- prediction helpers ----------
_face_cache = {"face": None, "p": {}}


def cached(name, face_bgr):
    """P(spoof) of one model for this face, computed once per face (the hybrid reuses the
    texture and CNN scores when "Compare all" has already computed them for this frame)."""
    if _face_cache["face"] is not face_bgr:
        _face_cache["face"], _face_cache["p"] = face_bgr, {}
    if name not in _face_cache["p"]:
        _face_cache["p"][name] = float(MODEL_FNS[name][0](face_bgr))
    return _face_cache["p"][name]


def verdict(p, thr):
    """(label, confidence %) from a raw P(spoof)."""
    s = spoof_score(p, thr)
    return ("SPOOF", s * 100) if p >= thr else ("REAL", (1 - s) * 100)


def predict(name, face_bgr):
    fn, _ = MODEL_FNS[name]
    t0 = time.perf_counter()
    p = float(fn(face_bgr)) if name == HYBRID_NAME else cached(name, face_bgr)
    return p, (time.perf_counter() - t0) * 1000


# ---------- drawing ----------
GREEN, RED, WHITE = (40, 200, 40), (220, 40, 40), (255, 255, 255)  # RGB


def draw_result(frame_rgb, box, lines, mirror=False):
    """Draw the face box and one text line per (text, is_spoof) on an RGB frame."""
    img = frame_rgb.copy()
    H, W = img.shape[:2]
    if mirror:
        img = np.ascontiguousarray(img[:, ::-1])
    if box is None:
        cv2.putText(img, "No face detected", (15, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    max(0.6, W / 900), WHITE, 2, cv2.LINE_AA)
        return img
    x, y, w, h = box
    if mirror:
        x = W - x - w
    x1, y1 = max(0, int(x)), max(0, int(y))
    x2, y2 = min(W - 1, int(x + w)), min(H - 1, int(y + h))
    any_spoof = any(s for _, s in lines)
    cv2.rectangle(img, (x1, y1), (x2, y2), RED if any_spoof else GREEN, max(2, W // 300))

    scale = max(0.5, W / 1100)
    th = int(32 * scale)
    # put the text block above the box, or below it if there is no room
    ty = y1 - th * len(lines) - 4 if y1 - th * len(lines) - 4 > 0 else y2 + 4
    for i, (text, is_spoof) in enumerate(lines):
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
        top = ty + i * th
        cv2.rectangle(img, (x1, top), (x1 + tw + 10, top + th), RED if is_spoof else GREEN, -1)
        cv2.putText(img, text, (x1 + 5, top + th - int(9 * scale)), cv2.FONT_HERSHEY_SIMPLEX,
                    scale, WHITE, 2, cv2.LINE_AA)
    return img


def short(name):
    return name.split(" (")[0].replace(" + SVM", "")


# ---------- tab 1: live webcam ----------
def new_state():
    return {name: deque(maxlen=SMOOTH_FRAMES) for name in MODEL_NAMES}


DEBUG_DIR = ROOT / "debug" if os.environ.get("ANTISPOOF_DEBUG") == "1" else None
_debug_count = 0


def save_debug(frame_rgb, frame_bgr, face):
    """Debug only: keep every 10th webcam frame (up to 20) to inspect offline."""
    global _debug_count
    _debug_count += 1
    if DEBUG_DIR is None or _debug_count % 10 or _debug_count > 200:
        return
    DEBUG_DIR.mkdir(exist_ok=True)
    i = _debug_count // 10
    np.save(DEBUG_DIR / f"frame_{i:02d}_rgb.npy", frame_rgb)  # exactly what Gradio sent
    cv2.imwrite(str(DEBUG_DIR / f"frame_{i:02d}.jpg"), frame_bgr)
    if face is not None:
        cv2.imwrite(str(DEBUG_DIR / f"face_{i:02d}.jpg"), face)


def live_frame(frame_rgb, model_choice, state):
    if frame_rgb is None:
        return None, "Waiting for webcam...", state
    if state is None:
        state = new_state()
    frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

    box = detector.detect(frame_bgr)
    face = crop_face(frame_bgr, box) if box is not None else None
    save_debug(frame_rgb, frame_bgr, face)
    if face is None or face.size == 0:
        for hist in state.values():
            hist.clear()  # new face -> start the average again
        return draw_result(frame_rgb, None, [], mirror=True), "No face detected", state

    names = MODEL_NAMES if model_choice == COMPARE_ALL else [model_choice]
    lines, rows = [], []
    for name in names:
        p, ms = predict(name, face)
        state[name].append(p)
        p_avg = float(np.mean(state[name]))  # smooth over the last ~10 frames
        label, conf = verdict(p_avg, MODEL_FNS[name][1])
        prefix = f"{short(name)}: " if len(names) > 1 else ""
        lines.append((f"{prefix}{label} {conf:.0f}%", label == "SPOOF"))
        rows.append(f"| {name} | **{label}** | {conf:.0f}% | {p_avg:.3f} | {ms:.1f} ms |")

    table = ("| Model | Result | Confidence | P(spoof), avg of last "
             f"{len(state[names[0]])} frames | Time |\n|---|---|---|---|---|\n" + "\n".join(rows))
    return draw_result(frame_rgb, box, lines, mirror=True), table, state


def reset_state(_):
    return new_state()


# ---------- tab 2: upload ----------
def upload_predict(img_rgb, model_choice):
    if img_rgb is None:
        return None, "Upload an image first."
    img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    box = detector.detect(img_bgr)
    face = crop_face(img_bgr, box) if box is not None else None
    if face is None or face.size == 0:
        return draw_result(img_rgb, None, []), "No face detected."
    names = MODEL_NAMES if model_choice == COMPARE_ALL else [model_choice]
    lines, rows = [], []
    for name in names:
        p, ms = predict(name, face)
        label, conf = verdict(p, MODEL_FNS[name][1])
        prefix = f"{short(name)}: " if len(names) > 1 else ""
        lines.append((f"{prefix}{label} {conf:.0f}%", label == "SPOOF"))
        rows.append(f"| {name} | **{label}** | {conf:.0f}% | {p:.3f} | {ms:.1f} ms |")
    table = "| Model | Result | Confidence | P(spoof) | Time |\n|---|---|---|---|---|\n" + "\n".join(rows)
    return draw_result(img_rgb, box, lines), table


# ---------- tab 3: results ----------
def load_csv(name):
    path = OUTPUTS / name
    return pd.read_csv(path).round(4) if path.exists() else pd.DataFrame()


def maybe_image(name, label):
    path = OUTPUTS / name
    return gr.Image(str(path), label=label, interactive=False) if path.exists() else None


# ---------- UI ----------
CHOICES = MODEL_NAMES + [COMPARE_ALL]
INTRO = """# Face Anti-Spoofing: LBP / LPQ texture vs CNN
Is the face in front of the camera **real (live)** or a **spoof**: a printed photo, a paper mask,
a phone or laptop screen, or a 3D mask? Pick a model and try it.
*Confidence is rescaled so that 50% is each model's decision threshold.*"""

with gr.Blocks(title="Face Anti-Spoofing") as demo:
    gr.Markdown(INTRO)
    with gr.Tab("Live demo"):
        state = gr.State(None)
        model_live = gr.Dropdown(CHOICES, value="Color LBP + LPQ", label="Model")
        with gr.Row():
            cam = gr.Image(sources=["webcam"], streaming=True, type="numpy", label="Webcam",
                           webcam_options=gr.WebcamOptions(mirror=True))
            out_live = gr.Image(type="numpy", label="Prediction")
        info_live = gr.Markdown()
        gr.Markdown("Tip: hold up a photo of a face on your phone, or a printed photo, "
                    "to see a spoof. The label is averaged over the last 10 frames.")
        cam.stream(live_frame, [cam, model_live, state], [out_live, info_live, state],
                   stream_every=0.1, time_limit=600, concurrency_limit=4)
        model_live.change(reset_state, model_live, state)

    with gr.Tab("Upload image"):
        with gr.Row():
            with gr.Column():
                img_in = gr.Image(sources=["upload", "clipboard"], type="numpy", label="Photo")
                model_up = gr.Dropdown(CHOICES, value=COMPARE_ALL, label="Model")
                btn = gr.Button("Predict", variant="primary")
            img_out = gr.Image(type="numpy", label="Prediction")
        info_up = gr.Markdown()
        btn.click(upload_predict, [img_in, model_up], [img_out, info_up])

    with gr.Tab("Results"):
        gr.Markdown("### Test-set results: CelebA-Spoof (official test split), NUAA (people not seen in "
                    "training) and LCC-FASD (official test list)\n"
                    "FAR = spoofs accepted as real; FRR = real faces rejected; "
                    "HTER = (FAR + FRR) / 2. Lower is better. "
                    "*Color LBP + LPQ* averages two SVMs: color LBP and color LPQ (blur-robust texture).")
        gr.Dataframe(load_csv("metrics.csv"), label="Summary metrics", interactive=False)
        with gr.Row():
            maybe_image("roc.png", "ROC curves")
            maybe_image("per_attack.png", "FAR per attack type")
        gr.Dataframe(load_csv("per_attack.csv"), label="FAR per attack type", interactive=False)
        maybe_image("cnn_training_curve.png", "CNN training curve")

if __name__ == "__main__":
    demo.launch()
