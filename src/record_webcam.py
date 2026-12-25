"""Step 1 (measure): record a small labelled webcam test set, through the browser.

Frames are captured with the SAME Gradio webcam component as app.py, so they are exactly what
the models see in the live demo, and saved losslessly (PNG): a JPEG re-save changes the
Color LBP score a lot, so it would measure the wrong thing.

Each clip = one person, one kind of face, one lighting setup. Saved to:
    webcam_data/<person>/<kind>/<lighting>/<session time>/frame_000.png ...
  kind     : live (your real face), phone (photo shown on a phone), laptop (photo on a
             laptop/monitor screen), print (printed photo)
  lighting : one short word, e.g. classroom, bright, dim, lamp

How: start the webcam, fill in the boxes, tick "Record". After the start delay (default 10 s,
time to prop up a phone and step out of view) it saves ~5 frames per second and stops by
itself after 30 frames (~6 s). The status line shows how many saved frames contain a face.
These are images of real people: webcam_data/ is git-ignored and must never be uploaded.

Run:  python src/record_webcam.py     then open http://127.0.0.1:7862
"""
import re
import time
from datetime import datetime
from pathlib import Path

import cv2
import gradio as gr

from features import FaceDetector

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "webcam_data"
KINDS = ["live", "phone", "laptop", "print"]
N_FRAMES = 30


_det = FaceDetector()


def count_faces(img_bgr):
    """How many faces the app's detector sees (the app only checks the largest one)."""
    if _det.yunet is None:
        return 1
    H, W = img_bgr.shape[:2]
    scale = min(1.0, 640 / max(H, W))
    small = cv2.resize(img_bgr, (round(W * scale), round(H * scale)))
    _det.yunet.setInputSize((small.shape[1], small.shape[0]))
    _, faces = _det.yunet.detect(small)
    return 0 if faces is None else len(faces)


def clean(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", (text or "").strip()).strip("_")


def on_frame(frame_rgb, person, kind, lighting, delay, recording, rec):
    """Save the frame while recording. rec = {"t0": start time, "dir": folder, "n": frames saved} or None."""
    if rec is not None and rec.get("done"):
        return rec, False, gr.update()  # a late frame after the clip finished: ignore it
    if frame_rgb is None or not recording:
        return None, gr.update(), "Not recording."
    person, lighting = clean(person), clean(lighting)
    if not person or not lighting:
        return None, False, "Fill in person and lighting first."
    if rec is None:
        rec = {"t0": time.time() + float(delay or 0), "n": 0}
    wait = rec["t0"] - time.time()
    if wait > 0:
        return rec, gr.update(), f"Starting in {wait:.0f} s... set up and step out of view."
    if "dir" not in rec:
        rec["dir"] = DATA / person / kind / lighting / datetime.now().strftime("%Y%m%d_%H%M%S")
        rec["dir"].mkdir(parents=True, exist_ok=True)
    frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(rec["dir"] / f"frame_{rec['n']:03d}.png"), frame_bgr, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    rec["n"] += 1
    n_faces = count_faces(frame_bgr)
    rec["multi"] = rec.get("multi", 0) + (n_faces > 1)
    rec["with_face"] = rec.get("with_face", 0) + (n_faces > 0)
    warn = (f"\n\n**Warning: {rec['multi']} frames had MORE THAN ONE face.** For spoof clips keep "
            "your real face out of the picture, or the app checks your real face instead.") if rec["multi"] else ""
    where = rec["dir"].relative_to(ROOT).as_posix() + f"  (face found in {rec['with_face']}/{rec['n']} frames)"
    if rec["with_face"] < rec["n"] // 2:
        warn += "\n\n**Warning: most frames have NO face.** Make sure the face is clearly visible."
    if rec["n"] >= N_FRAMES:
        rec["done"] = True
        return rec, False, f"Done: saved {rec['n']} frames ({frame_rgb.shape[1]}x{frame_rgb.shape[0]}) to {where}" + warn
    return rec, gr.update(), f"Recording... {rec['n']}/{N_FRAMES} frames -> {where}" + warn


def list_clips():
    clips = sorted({p.parent.relative_to(DATA).as_posix() for p in DATA.glob("*/*/*/*/frame_*.png")})
    return "\n".join(f"- {c}  ({len(list((DATA / c).glob('frame_*.png')))} frames)" for c in clips) or "(none yet)"


with gr.Blocks(title="Record webcam test set") as demo:
    gr.Markdown("# Record webcam test set\nOne clip = one person + one kind + one lighting. "
                f"Tick **Record**: it saves {N_FRAMES} frames (~6 s) and stops by itself.")
    rec_state = gr.State(None)
    with gr.Row():
        person = gr.Textbox("me", label="Person (a short name)")
        kind = gr.Dropdown(KINDS, value="live", label="Kind of face")
        lighting = gr.Textbox("classroom", label="Lighting (one word)")
        delay = gr.Slider(0, 30, value=10, step=1, label="Start delay (s)")
    recording = gr.Checkbox(False, label="Record")
    cam = gr.Image(sources=["webcam"], streaming=True, type="numpy", label="Webcam",
                   webcam_options=gr.WebcamOptions(mirror=True))
    status = gr.Markdown("Not recording.")
    clips = gr.Markdown(list_clips())
    gr.Button("Refresh list of recorded clips").click(list_clips, None, clips)
    cam.stream(on_frame, [cam, person, kind, lighting, delay, recording, rec_state],
               [rec_state, recording, status], stream_every=0.2, time_limit=3600)
    # a new clip starts only when YOU tick Record (not when it un-ticks itself at the end)
    recording.change(lambda r, s: None if r else s, [recording, rec_state], rec_state)

if __name__ == "__main__":
    demo.launch(server_port=7862)
