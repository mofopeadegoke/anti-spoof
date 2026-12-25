"""FR8 (Gradio app: live webcam, model switch, smoothing, 'No face detected', upload tab, results tab)."""
import numpy as np
import pytest

import app


@pytest.fixture
def frame(face):
    """A 480x640 RGB frame with the synthetic face pasted in; the detector is told where it is."""
    img = np.full((480, 640, 3), 90, np.uint8)
    img[150:330, 240:400] = face[..., ::-1]
    return img


@pytest.fixture
def fake_detector(monkeypatch):
    monkeypatch.setattr(app.detector, "detect", lambda img: (240.0, 150.0, 160.0, 180.0))


@pytest.mark.req("FR8")
def test_all_four_models_available_in_dropdown():
    assert app.MODEL_NAMES == ["Gray LBP + SVM", "Color LBP + LPQ", "CNN (MobileNetV3)", "Hybrid (LBP+LPQ + CNN)"]
    assert app.COMPARE_ALL in app.CHOICES


@pytest.mark.req("FR8")
def test_no_face_detected_message():
    img, text, state = app.live_frame(np.full((480, 640, 3), 127, np.uint8), app.MODEL_NAMES[0], None)
    assert text == "No face detected" and img.shape == (480, 640, 3)


@pytest.mark.req("FR8")
@pytest.mark.parametrize("model", app.CHOICES)
def test_live_frame_labels_every_model(frame, fake_detector, model):
    img, text, state = app.live_frame(frame, model, None)
    assert img.shape == frame.shape and not np.array_equal(img, frame)     # box and label drawn
    assert ("REAL" in text) or ("SPOOF" in text)
    if model == app.COMPARE_ALL:
        assert all(n in text for n in app.MODEL_NAMES)


@pytest.mark.req("FR8")
def test_live_predictions_are_smoothed_over_last_10_frames(frame, fake_detector):
    state = None
    for _ in range(15):
        _, text, state = app.live_frame(frame, app.MODEL_NAMES[0], state)
    assert len(state[app.MODEL_NAMES[0]]) == app.SMOOTH_FRAMES == 10
    assert "avg of last 10 frames" in text


@pytest.mark.req("FR8")
def test_upload_tab(frame, fake_detector):
    img, text = app.upload_predict(frame, app.COMPARE_ALL)
    assert img.shape == frame.shape and text.count("|") > 10
    assert app.upload_predict(None, app.MODEL_NAMES[0])[1] == "Upload an image first."


@pytest.mark.req("FR1")
@pytest.mark.parametrize("p,thr,label", [(0.9, 0.5, "SPOOF"), (0.1, 0.5, "REAL"), (0.5, 0.5, "SPOOF"), (0.44, 0.4488, "REAL")])
def test_verdict_uses_the_fixed_threshold(p, thr, label):
    got, conf = app.verdict(p, thr)
    assert got == label and 50 <= conf <= 100


@pytest.mark.req("FR8")
def test_results_tab_files_exist():
    for f in ("metrics.csv", "per_attack.csv", "roc.png", "per_attack.png", "cnn_training_curve.png"):
        assert (app.OUTPUTS / f).exists(), f
