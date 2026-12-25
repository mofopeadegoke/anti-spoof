"""Evaluation outputs (FR9-FR10), speed (NFR4), licence and data protection (NFR1),
no test-set leakage (NFR3) and reproducibility (NFR5)."""
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
MODELS4 = ["Gray LBP + SVM", "Color LBP + LPQ", "CNN (MobileNetV3)", "Hybrid (LBP+LPQ + CNN)"]
SETS = ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD"]


@pytest.fixture(scope="module")
def metrics():
    m = pd.read_csv(OUT / "metrics.csv")
    return m[m.model.isin(MODELS4)]          # the file also holds the colour LBP / LPQ parts on their own


@pytest.mark.req("FR9")
def test_metrics_table_covers_all_models_and_test_sets(metrics):
    for s in SETS:
        assert set(metrics[metrics.test_set.str.startswith(s.split(" ")[0])].model) == set(MODELS4), s
    for col in ("Accuracy", "FAR", "FRR", "HTER", "TPR", "FPR", "PPV", "AUC", "ms_per_face"):
        assert col in metrics


@pytest.mark.req("FR9")
def test_metrics_are_internally_consistent(metrics):
    m = metrics
    assert np.allclose(m.HTER, (m.FAR + m.FRR) / 2, atol=1e-3)
    assert np.allclose(m.TPR, 1 - m.FAR, atol=1e-3) and np.allclose(m.FPR, m.FRR, atol=1e-3)
    assert np.allclose(m.Accuracy, (m.TP + m.TN) / (m.TP + m.TN + m.FP + m.FN), atol=1e-3)
    assert np.allclose(m.PPV, m.TP / (m.TP + m.FP), atol=1e-3)
    assert ((m.TP + m.FN) == m.n_spoof).all() and ((m.TN + m.FP) == m.n_real).all()


@pytest.mark.req("FR9")
def test_rates_function():
    from evaluate import rates
    y = np.array([1, 1, 1, 1, 0, 0])            # 4 spoofs, 2 live
    pred = np.array([1, 0, 1, 1, 1, 0])         # 1 spoof accepted, 1 live rejected
    far, frr = rates(y, pred)
    assert far == pytest.approx(0.25) and frr == pytest.approx(0.5)


@pytest.mark.req("FR9")
def test_eer_threshold_balances_far_and_frr():
    from train import eer_threshold
    rng = np.random.default_rng(42)
    y = np.r_[np.zeros(500), np.ones(500)]
    p = np.r_[rng.beta(2, 5, 500), rng.beta(5, 2, 500)]
    thr, far, frr = eer_threshold(y, p)
    assert abs(far - frr) < 0.01 and 0.3 < thr < 0.7


@pytest.mark.req("FR10")
def test_per_attack_table_has_types_1_to_10_and_groups():
    t = pd.read_csv(OUT / "per_attack.csv")
    text = t.to_string()
    for name in ("Photo", "Poster", "A4", "Face mask", "Upper-body", "Region", "PC", "Pad", "Phone", "3D"):
        assert name in text, name
    for m in ("Gray", "Color", "CNN", "Hybrid"):
        assert m in text, m


@pytest.mark.req("FR9")
def test_plots_exist():
    for f in ("roc.png", "per_attack.png", "confusion_matrices.png", "cnn_training_curve.png"):
        assert (OUT / f).stat().st_size > 10_000, f


@pytest.mark.req("NFR4")
def test_recorded_speed_fast_enough_for_live_demo(metrics):
    assert (metrics.ms_per_face < 100).all()            # < 0.1 s per face on the laptop CPU


@pytest.mark.req("NFR4")
def test_live_speed_on_this_cpu(face):
    import app
    for name in app.MODEL_NAMES:
        app.predict(name, face)                          # warm-up
        t0 = time.perf_counter()
        for _ in range(3):
            app.predict(name, face.copy())
        assert (time.perf_counter() - t0) / 3 < 0.5, name


@pytest.mark.req("NFR1")
def test_gitignore_keeps_data_and_faces_out():
    ignored = (ROOT / ".gitignore").read_text().split()
    for d in ("data/", "features/", "webcam_data/", "debug/", "outputs/crop_check/", "outputs/box_check/"):
        assert d in ignored, d


@pytest.mark.req("NFR1")
def test_no_dataset_or_webcam_images_tracked_by_git():
    try:
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("not a git repository")
    images = [f for f in files if re.search(r"\.(jpe?g|png|bmp|npy)$", f, re.I)]
    allowed = re.compile(r"^(docs/figures/|outputs/)[^/]*\.png$|^outputs/v\d/[^/]*\.png$")
    bad = [f for f in images if not allowed.match(f)]
    assert not bad, bad
    assert not any(f.startswith(("data/", "webcam_data/", "features/", "debug/")) for f in files)


@pytest.mark.req("NFR3")
@pytest.mark.needs_data
def test_official_splits_share_almost_no_people():
    """We use the datasets' OFFICIAL splits. They are almost, but not perfectly, person-disjoint:
    CelebA-Spoof has 2 subject ids in both (3 test images) and LCC-FASD's lists put frames of
    3 YouTube videos in both (46 test images). Removing those 49 of 11,603 test images changes
    any HTER by at most 0.5 points (tests/README.md). This test fails if the overlap ever grows."""
    s = pd.read_csv(ROOT / "data" / "subset.csv")
    shared = set(s[s.split == "train"].subject) & set(s[s.split == "test"].subject)
    assert shared <= {5028, 9735}
    mix = pd.read_csv(ROOT / "data" / "mix.csv")
    nuaa = mix[mix.dataset == "nuaa"]
    assert not set(nuaa[nuaa.split == "train"].group) & set(nuaa[nuaa.split == "test"].group)
    lcc = mix[mix.dataset == "lcc"].assign(video=lambda d: d.path.str.extract(r"LCC_FASD/(.*?_id\d+)_")[0])
    shared = set(lcc[lcc.split == "train"].video.dropna()) & set(lcc[lcc.split == "test"].video.dropna())
    assert shared <= {"YOUTUBE_id42", "YOUTUBE_id43", "YOUTUBE_id48"}


@pytest.mark.req("NFR3")
def test_training_code_never_reads_test_features():
    """train.py loads only features/train_*.npy and train_meta.csv; no test file is ever opened."""
    src = re.sub(r"#.*", "", (ROOT / "src" / "train.py").read_text())
    loads = re.findall(r'(?:np\.load|read_csv)\((.*?)\)', src)
    assert loads and all("train_" in l for l in loads), loads
    assert not re.search(r'["\']test_\w*\.(npy|csv)|split\s*==\s*["\']test', src)


@pytest.mark.req("NFR5")
def test_seed_42_everywhere():
    for f in ("train.py", "train_cnn.py", "features.py"):
        assert re.search(r"(SEED\s*=\s*42|seed=42)", (ROOT / "src" / f).read_text()), f
