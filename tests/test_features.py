"""FR2 (LBP features), FR3 (colour features), FR4 (LPQ), DR1 (face cropping, box scaling), DR2 (JPEG step)."""
import cv2
import numpy as np
import pytest

import features as F


@pytest.mark.req("FR2")
def test_gray_lbp_shape_and_normalised(face):
    f = F.gray_lbp(face)
    assert f.shape == (118,)                              # 59 bins x radii 1 and 2
    assert np.allclose([f[:59].sum(), f[59:].sum()], 1, atol=1e-5)
    assert (f >= 0).all()


@pytest.mark.req("FR3")
def test_color_lbp_shape_six_channels(face):
    f = F.color_lbp(face)
    assert f.shape == (708,)                              # Y Cr Cb H S V x 2 radii x 59
    assert np.allclose(f.reshape(12, 59).sum(1), 1, atol=1e-5)


@pytest.mark.req("FR3")
def test_color_channels_are_ycrcb_then_hsv(face):
    ch = F.color_channels(face)
    assert len(ch) == 6
    ycrcb, hsv = cv2.cvtColor(face, cv2.COLOR_BGR2YCrCb), cv2.cvtColor(face, cv2.COLOR_BGR2HSV)
    for i in range(3):
        assert np.array_equal(ch[i], ycrcb[..., i]) and np.array_equal(ch[3 + i], hsv[..., i])


@pytest.mark.req("FR4")
def test_color_lpq_shape(face):
    f = F.color_lpq(face)
    assert f.shape == (1536,)
    assert np.allclose(f.reshape(6, 256).sum(1), 1, atol=1e-5)


@pytest.mark.req("FR4")
def test_lpq_is_blur_tolerant_compared_with_lbp(face):
    """LPQ was added because it is insensitive to blur: its histogram changes less than LBP's."""
    g = cv2.cvtColor(cv2.resize(face, (128, 128)), cv2.COLOR_BGR2GRAY)
    b = cv2.GaussianBlur(g, (0, 0), 1.0)
    d_lpq = np.abs(F.lpq_hist(g) - F.lpq_hist(b)).sum()
    d_lbp = np.abs(F.lbp_hist(g, 1) - F.lbp_hist(b, 1)).sum()
    assert d_lpq < d_lbp


@pytest.mark.req("NFR2")
def test_one_pass_extractor_matches_separate_extractors(face):
    """extract_features.py uses all_features(); the app uses the separate functions. Must be equal."""
    allf = F.all_features(face)
    for k, fn in F.EXTRACTORS.items():
        assert np.allclose(allf[k], fn(face))


@pytest.mark.req("FR2")
def test_any_input_size_is_resized_to_128(face):
    assert F.resize_face(face, jpeg_quality=None).shape == (128, 128, 3)
    assert np.allclose(F.gray_lbp(face), F.gray_lbp(cv2.resize(face, (400, 450))), atol=0.05)


@pytest.mark.req("DR1")
def test_dataset_box_is_scaled_from_224(tmp_path):
    img = tmp_path / "000001.jpg"
    (tmp_path / "000001_BB.txt").write_text("56 28 112 140 0.99\n")
    x, y, w, h = F.read_dataset_box(img, img_w=640, img_h=448)
    assert (x, y, w, h) == pytest.approx((160, 56, 320, 280))


@pytest.mark.req("DR1")
@pytest.mark.parametrize("box,expected", [((10, 20, 30, 40), (40, 30)),       # inside
                                          ((-20, -20, 50, 50), (30, 30)),     # clamped at top-left
                                          ((80, 80, 100, 100), (20, 20)),     # clamped at bottom-right
                                          ((200, 200, 10, 10), None)])        # fully outside
def test_crop_face_clamps_to_borders(box, expected):
    img = np.zeros((100, 100, 3), np.uint8)
    crop = F.crop_face(img, box)
    assert (crop is None) if expected is None else crop.shape[:2] == expected


@pytest.mark.req("DR2")
def test_training_jpeg_qualities_are_reproducible_and_in_range():
    q = F.train_jpeg_qualities(1000)
    assert q.min() >= 40 and q.max() <= 80
    assert np.array_equal(q, F.train_jpeg_qualities(1000))   # seed 42


@pytest.mark.req("DR2")
def test_jpeg_roundtrip_changes_pixels_but_keeps_shape(face):
    out = F.jpeg_roundtrip(face, 60)
    assert out.shape == face.shape and not np.array_equal(out, face)


@pytest.mark.req("FR8")
def test_face_detector_returns_none_without_a_face():
    det = F.FaceDetector()
    assert det.detect(np.full((480, 640, 3), 127, np.uint8)) is None
