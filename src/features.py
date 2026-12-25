"""Shared preprocessing + LBP features. Used by training AND the app.

Pipeline:  image (BGR) -> crop face -> resize 128x128 -> JPEG -> gray / YCbCr / HSV -> texture histograms

  gray_lbp(face)  -> 118 numbers   LBP of the gray image at radius 1 and 2 (2 x 59)
  color_lbp(face) -> 708 numbers   LBP of the 6 channels Y, Cr, Cb, H, S, V at radius 1 and 2 (6 x 2 x 59)
  color_lpq(face) -> 1536 numbers  LPQ of the same 6 channels (6 x 256)

Why 128x128 and two radii: at 64x64 the fine screen/print patterns (moire, pixel grid) mostly
disappear; a bigger face and a second LBP radius keep them (webcam AUC 0.69 -> 0.83 in our tests).
Why LPQ: it describes texture from the local Fourier phase, which blur does not change, so it is
robust to soft webcam images (Ojansivu & Heikkila 2008; used for anti-spoofing by Boulkenafet et al.).
"""
from pathlib import Path

import cv2
import numpy as np
from scipy.signal import convolve2d
from skimage.feature import local_binary_pattern

FACE_SIZE = 128
LBP_P, LBP_RADII = 8, (1, 2)
N_BINS = LBP_P * (LBP_P - 1) + 3  # 59 bins for "nri_uniform" with P=8
LPQ_WIN = 7                       # LPQ window size (7x7)
BB_REF_SIZE = 224                 # CelebA-Spoof boxes are given for a 224x224 image


# ---------- cropping ----------
def read_dataset_box(img_path, img_w, img_h):
    """Read <name>_BB.txt and scale the box from 224x224 to the real image size."""
    img_path = Path(img_path)
    vals = (img_path.with_name(img_path.stem + "_BB.txt")).read_text().split()
    x, y, w, h = (float(v) for v in vals[:4])
    sx, sy = img_w / BB_REF_SIZE, img_h / BB_REF_SIZE
    return x * sx, y * sy, w * sx, h * sy


def crop_face(img, box):
    """Crop box (x, y, w, h) in pixels from img, clamped to the image borders."""
    H, W = img.shape[:2]
    x, y, w, h = box
    x1, y1 = max(0, int(round(x))), max(0, int(round(y)))
    x2, y2 = min(W, int(round(x + w))), min(H, int(round(y + h)))
    if x2 <= x1 or y2 <= y1:
        return None
    return img[y1:y2, x1:x2]


def load_dataset_face(img_path):
    """Load a dataset image and return its face crop (BGR, original resolution)."""
    img = cv2.imread(str(img_path))
    if img is None:
        return None
    return crop_face(img, read_dataset_box(img_path, img.shape[1], img.shape[0]))


# ---------- face detection (webcam / uploads; the dataset uses its own BB boxes) ----------
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
_YUNET = MODELS_DIR / "face_detection_yunet_2023mar.onnx"

# The detector's box is not shaped like the dataset's BB box. These numbers reshape the
# detector box so the crop looks like the training crops (measured by calibrate_box.py).
BOX_ADJUST = {"dx": -0.008, "dy": -0.019, "sw": 0.947, "sh": 1.055}


class FaceDetector:
    """OpenCV DNN face detector (YuNet), with a Haar cascade fallback."""

    def __init__(self, min_conf=0.7):
        self.yunet = self.haar = None
        if _YUNET.exists() and hasattr(cv2, "FaceDetectorYN"):
            self.yunet = cv2.FaceDetectorYN.create(str(_YUNET), "", (320, 320), min_conf)
        else:
            self.haar = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    def raw_box(self, img):
        """Largest face as (x, y, w, h) straight from the detector, or None."""
        if self.yunet is not None:
            H, W = img.shape[:2]
            scale = min(1.0, 640 / max(H, W))  # detect on a smaller copy for speed
            small = cv2.resize(img, (round(W * scale), round(H * scale))) if scale < 1 else img
            self.yunet.setInputSize((small.shape[1], small.shape[0]))
            _, faces = self.yunet.detect(small)
            if faces is None or len(faces) == 0:
                return None
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])[:4] / scale
            return float(x), float(y), float(w), float(h)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = self.haar.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
        if len(faces) == 0:
            return None
        return tuple(float(v) for v in max(faces, key=lambda f: f[2] * f[3]))

    def detect(self, img):
        """Largest face box (x, y, w, h), reshaped to match the dataset's BB style, or None."""
        box = self.raw_box(img)
        if box is None:
            return None
        x, y, w, h = box
        a = BOX_ADJUST
        cx, cy = x + w / 2 + a["dx"] * w, y + h / 2 + a["dy"] * h
        nw, nh = w * a["sw"], h * a["sh"]
        return cx - nw / 2, cy - nh / 2, nw, nh


# ---------- preprocessing ----------
# ---------- JPEG normalisation (removes the dataset's compression shortcut) ----------
# In CelebA-Spoof every live image is a JPEG at quality ~75 and every spoof at ~95, so a
# model can tell them apart from compression alone. We therefore re-save EVERY face as a JPEG
# after resizing it, so all faces carry the same kind of compression:
#   training: a random quality per image in JPEG_TRAIN_RANGE (so quality carries no label info)
#   test set and app: the fixed JPEG_QUALITY
JPEG_QUALITY = 60
JPEG_TRAIN_RANGE = (40, 80)


def jpeg_roundtrip(img, quality):
    """Encode img as a JPEG at the given quality and decode it again."""
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, int(quality)])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def train_jpeg_qualities(n, seed=42):
    """One random JPEG quality per training image (reproducible)."""
    lo, hi = JPEG_TRAIN_RANGE
    return np.random.default_rng(seed).integers(lo, hi + 1, size=n)


# ---------- lighting augmentation (training only) ----------
# The dataset's real faces are mostly well lit, so the models learned "dark / grainy / cool light
# = spoof" and called a real face in a dim classroom a spoof. To unlearn that, training adds ONE
# extra copy of EVERY image (live and spoof alike) with random lighting: colour temperature,
# gamma, lower contrast, under/over-exposure, sensor noise, slight blur. Because both classes get
# the same changes, lighting can no longer tell live from spoof. Never used on test data or in the app.
def lighting_augment(face, rng):
    """Random lighting change of a BGR uint8 image (rng = np.random.Generator)."""
    f = face.astype(np.float32) / 255.0
    t = rng.uniform(-0.25, 0.25)                                   # warm <-> cool light
    f *= np.array([1 - t, 1 + rng.uniform(-0.05, 0.05), 1 + t], np.float32)  # B, G, R gains
    f = f ** rng.uniform(0.7, 1.4)                                 # gamma
    m = f.mean()
    f = m + rng.uniform(0.6, 1.0) * (f - m)                        # lower contrast
    f = np.clip(f * rng.uniform(0.45, 1.25), 0, 1) * 255           # exposure
    if rng.random() < 0.6:
        f += rng.normal(0, rng.uniform(1, 6), f.shape)             # sensor noise
    f = np.clip(f, 0, 255).astype(np.uint8)
    if rng.random() < 0.3:
        f = cv2.GaussianBlur(f, (0, 0), rng.uniform(0.3, 1.0))     # slight blur
    return f


def resize_face(face, size=FACE_SIZE, jpeg_quality=JPEG_QUALITY, aug_seed=None):
    """Resize a face crop to size x size, then JPEG-normalise it (None = skip the JPEG step).

    aug_seed (training only): apply lighting_augment with this seed before the JPEG step.
    """
    face = cv2.resize(face, (size, size), interpolation=cv2.INTER_AREA)
    if aug_seed is not None:
        face = lighting_augment(face, np.random.default_rng(aug_seed))
    return face if jpeg_quality is None else jpeg_roundtrip(face, jpeg_quality)


def lbp_hist(channel, radius):
    """59-bin normalised LBP histogram of one 2D channel."""
    codes = local_binary_pattern(channel, P=LBP_P, R=radius, method="nri_uniform")
    hist, _ = np.histogram(codes, bins=N_BINS, range=(0, N_BINS))
    return (hist / max(hist.sum(), 1)).astype(np.float32)


def lpq_hist(channel, win=LPQ_WIN):
    """256-bin normalised LPQ histogram of one 2D channel (Ojansivu & Heikkila 2008, no decorrelation).

    For every pixel: the short-term Fourier transform of its win x win neighbourhood at 4 low
    frequencies -> real and imaginary part of each -> 8 signs -> one 8-bit code (0..255).
    """
    img = channel.astype(np.float64)
    r = (win - 1) / 2
    x = np.arange(-r, r + 1)[np.newaxis]
    w0 = np.ones_like(x)                                  # constant (frequency 0)
    w1 = np.exp(-2j * np.pi * x / win)                    # lowest non-zero frequency
    w2 = np.conj(w1)

    def stft(col, row):                                   # separable 2D filter, valid part only
        return convolve2d(convolve2d(img, col.T, "valid"), row, "valid")

    responses = [stft(w0, w1), stft(w1, w0), stft(w1, w1), stft(w1, w2)]
    parts = np.dstack([q for f in responses for q in (f.real, f.imag)])
    codes = ((parts > 0) * (2 ** np.arange(8))).sum(axis=2)
    hist = np.bincount(codes.ravel(), minlength=256)
    return (hist / max(hist.sum(), 1)).astype(np.float32)


def color_channels(face):
    """The 6 colour channels Y, Cr, Cb, H, S, V of a BGR face."""
    ycrcb = cv2.cvtColor(face, cv2.COLOR_BGR2YCrCb)  # OpenCV order: Y, Cr, Cb
    hsv = cv2.cvtColor(face, cv2.COLOR_BGR2HSV)
    return [ycrcb[..., i] for i in range(3)] + [hsv[..., i] for i in range(3)]


def gray_lbp(face_bgr, jpeg_quality=JPEG_QUALITY, aug_seed=None):
    """Gray LBP features (118,): radius 1 and 2. Input: BGR face crop of any size."""
    face = resize_face(face_bgr, jpeg_quality=jpeg_quality, aug_seed=aug_seed)
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
    return np.concatenate([lbp_hist(gray, R) for R in LBP_RADII])


def color_lbp(face_bgr, jpeg_quality=JPEG_QUALITY, aug_seed=None):
    """Color LBP features (708,): Y, Cr, Cb, H, S, V x radius 1 and 2. Input: BGR face crop of any size."""
    face = resize_face(face_bgr, jpeg_quality=jpeg_quality, aug_seed=aug_seed)
    return np.concatenate([lbp_hist(c, R) for c in color_channels(face) for R in LBP_RADII])


def color_lpq(face_bgr, jpeg_quality=JPEG_QUALITY, aug_seed=None):
    """Color LPQ features (1536,): Y, Cr, Cb, H, S, V x 256. Input: BGR face crop of any size."""
    face = resize_face(face_bgr, jpeg_quality=jpeg_quality, aug_seed=aug_seed)
    return np.concatenate([lpq_hist(c) for c in color_channels(face)])


def all_features(face_bgr, jpeg_quality=JPEG_QUALITY):
    """All three feature sets from ONE resize + JPEG step (same result as calling each function)."""
    face = resize_face(face_bgr, jpeg_quality=jpeg_quality)
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
    chans = color_channels(face)
    return {"gray_lbp": np.concatenate([lbp_hist(gray, R) for R in LBP_RADII]),
            "color_lbp": np.concatenate([lbp_hist(c, R) for c in chans for R in LBP_RADII]),
            "color_lpq": np.concatenate([lpq_hist(c) for c in chans])}


EXTRACTORS = {"gray_lbp": gray_lbp, "color_lbp": color_lbp, "color_lpq": color_lpq}
