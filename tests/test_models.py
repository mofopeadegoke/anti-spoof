"""FR1 (real/spoof decision), FR5 (SVMs), FR6 (CNN), FR7 (hybrid), NFR2 (same code as training),
NFR3 (thresholds from training/validation data only)."""
import json
from pathlib import Path

import numpy as np
import pytest

import cnn
import hybrid
from texture_models import load_texture_models

MODELS = Path(__file__).resolve().parent.parent / "models"


@pytest.fixture(scope="module")
def texture():
    return load_texture_models(MODELS)


@pytest.fixture(scope="module")
def cnn_model():
    return cnn.load_model(MODELS / "cnn_mobilenetv3.pt")


@pytest.mark.req("FR5")
def test_texture_models_load_and_return_probabilities(texture, face):
    assert set(texture) == {"Gray LBP + SVM", "Color LBP + LPQ"}
    for m in texture.values():
        p = m(face)
        assert 0.0 <= p <= 1.0 and 0.0 < m.threshold < 1.0


@pytest.mark.req("FR5")
def test_svms_are_scaler_plus_rbf_svc(texture):
    for m in texture.values():
        for svm in m.svms.values():
            assert list(svm.named_steps) == ["scaler", "svm"]
            assert svm.named_steps["svm"].kernel == "rbf"


@pytest.mark.req("FR5")
def test_fusion_is_mean_of_colour_lbp_and_lpq(texture, face):
    m = texture["Color LBP + LPQ"]
    from features import EXTRACTORS
    ps = [m.svms[k].predict_proba(EXTRACTORS[k](face)[None])[0, 1] for k in ("color_lbp", "color_lpq")]
    assert m(face) == pytest.approx(np.mean(ps))


@pytest.mark.req("FR6")
def test_cnn_has_two_outputs_and_predicts_probability(cnn_model, face):
    assert cnn_model.classifier[3].out_features == 2
    p = cnn.predict_spoof_prob(cnn_model, face)
    assert 0.0 <= p <= 1.0
    assert p == cnn.predict_spoof_prob(cnn_model, face)       # deterministic in eval mode


@pytest.mark.req("NFR2")
def test_cnn_app_path_equals_training_path(face):
    """Training: resize to 224 (cached) -> detail cap -> JPEG. App: face_to_rgb224. Must be identical."""
    import cv2
    from features import jpeg_roundtrip, resize_face
    cached = resize_face(face, size=224, jpeg_quality=None)
    train_img = cv2.cvtColor(jpeg_roundtrip(cnn.limit_detail(cached), cnn.JPEG_QUALITY), cv2.COLOR_BGR2RGB)
    assert np.array_equal(train_img, cnn.face_to_rgb224(face))


@pytest.mark.req("FR6")
def test_detail_cap_removes_fine_detail(face):
    import cv2
    big = cv2.resize(face, (224, 224))
    capped = cnn.limit_detail(big)
    assert capped.shape == big.shape
    lap = lambda im: cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    assert lap(capped) < lap(big)


@pytest.mark.req("FR7")
@pytest.mark.parametrize("thr", [0.2, 0.4488, 0.5976, 0.8])
def test_spoof_score_maps_threshold_to_half_and_keeps_order(thr):
    assert hybrid.spoof_score(thr, thr) == pytest.approx(0.5)
    assert hybrid.spoof_score(0.0, thr) == pytest.approx(0.0)
    assert hybrid.spoof_score(1.0, thr) == pytest.approx(1.0)
    p = np.linspace(0, 1, 101)
    assert np.all(np.diff(hybrid.spoof_score(p, thr)) >= 0)


@pytest.mark.req("FR7")
def test_hybrid_agrees_when_both_models_agree():
    assert hybrid.hybrid_score(0.9, 0.6, 0.9, 0.45) > hybrid.HYBRID_THRESHOLD
    assert hybrid.hybrid_score(0.1, 0.6, 0.1, 0.45) < hybrid.HYBRID_THRESHOLD
    # a confident model outvotes an unsure one
    assert hybrid.hybrid_score(0.61, 0.6, 0.02, 0.45) < hybrid.HYBRID_THRESHOLD


@pytest.mark.req("NFR3")
def test_thresholds_were_chosen_on_training_or_validation_data():
    thr = json.loads((MODELS / "thresholds.json").read_text())
    for key in ("gray_lbp", "color_lbp", "color_lpq", "fusion"):
        assert "cv_hter" in thr[key] and 0 < thr[key]["threshold"] < 1     # cross-validated on training data
    c = json.loads((MODELS / "cnn_threshold.json").read_text())
    assert 0 < c["threshold"] < 1
    assert any("val" in k.lower() for k in c)                               # chosen on the validation split


@pytest.mark.req("FR8")
def test_missing_model_files_are_skipped(tmp_path):
    """A smaller app package may ship only some models; the others are simply not offered."""
    import shutil
    for f in ("gray_lbp_svm.joblib", "thresholds.json"):
        shutil.copy(MODELS / f, tmp_path / f)
    assert set(load_texture_models(tmp_path, skip_missing=True)) == {"Gray LBP + SVM"}
    assert load_texture_models(tmp_path / "nothing", skip_missing=True) == {}


@pytest.mark.req("NFR6")
def test_model_download_checksums_match_the_local_models():
    """The files the app downloads must be exactly the models evaluated in the report."""
    import download_models as dm
    for name, digest in dm.MODEL_FILES.items():
        assert dm.sha256(MODELS / name) == digest, name
    assert dm.ensure_models(MODELS) == []        # nothing to download when all files are present


@pytest.mark.req("NFR6")
def test_model_download_rejects_a_corrupted_file(tmp_path, monkeypatch):
    import urllib.request
    import download_models as dm
    monkeypatch.setattr(urllib.request, "urlretrieve", lambda url, dest, reporthook=None: Path(dest).write_bytes(b"bad"))
    with pytest.raises(RuntimeError, match="corrupted"):
        dm.download("gray_lbp_svm.joblib", tmp_path)
    assert not any(tmp_path.iterdir())           # nothing half-written is left behind
