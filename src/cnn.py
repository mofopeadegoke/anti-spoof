"""Shared CNN code: MobileNetV3-Large (live vs spoof). Used by the Colab notebook AND the app.

  face_to_rgb224(face_bgr) -> 224x224 RGB uint8, detail-limited, JPEG-normalised
  limit_detail(img224)     -> shrink to DETAIL_SIZE (112) and scale back up to 224
  jpeg_rgb(rgb, quality)   -> JPEG round-trip of an RGB image (used for training augmentation)
  build_model(pretrained)  -> MobileNetV3-Large with a 2-class head (0 = live, 1 = spoof)
  load_model(path)         -> model on CPU in eval mode, weights from a state_dict file
  predict_spoof_prob(model, face_bgr) -> P(spoof) in [0, 1]
"""
import cv2
import numpy as np
import torch
from torch import nn
from torchvision.models import MobileNet_V3_Large_Weights, mobilenet_v3_large

from features import JPEG_QUALITY, jpeg_roundtrip, resize_face

INPUT_SIZE = 224
# Every face is shrunk to 112x112 and scaled back up before the CNN sees it (training, test, app).
# Why: in CelebA-Spoof the spoof crops are much bigger (median 260 px vs 183 px for live), so a
# full-detail CNN learned "lots of fine detail = spoof" and called big, sharp (or grainy, dim)
# webcam faces spoof. Almost every training face is bigger than 112 px, so after this step all
# faces carry the same amount of detail and sharpness can no longer give the label away.
DETAIL_SIZE = 112
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def limit_detail(img):
    """224x224 image (BGR or RGB) -> shrunk to DETAIL_SIZE, then scaled back up to 224x224."""
    small = cv2.resize(img, (DETAIL_SIZE, DETAIL_SIZE), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_LINEAR)


def face_to_rgb224(face_bgr, jpeg_quality=JPEG_QUALITY, detail=True):
    """BGR face crop (any size) -> 224x224 RGB uint8.

    Resized, detail-limited (see DETAIL_SIZE), then JPEG-normalised exactly like the LBP faces
    (see features.py), so the CNN can't use the dataset's compression shortcut.
    jpeg_quality=None, detail=False: the raw crop that train_cnn.py caches (it applies
    limit_detail and the JPEG step itself, in the same order, after loading from the cache).
    """
    face = resize_face(face_bgr, size=INPUT_SIZE, jpeg_quality=None)
    if detail:
        face = limit_detail(face)
    if jpeg_quality is not None:
        face = jpeg_roundtrip(face, jpeg_quality)
    return cv2.cvtColor(face, cv2.COLOR_BGR2RGB)


def jpeg_rgb(rgb, quality):
    """JPEG round-trip for an RGB uint8 image (encoded as BGR, like every other image)."""
    bgr = jpeg_roundtrip(cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2BGR), quality)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def normalize(x):
    """uint8 tensor (..., 3, H, W) -> float tensor with ImageNet normalisation."""
    mean = torch.tensor(IMAGENET_MEAN, device=x.device).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=x.device).view(3, 1, 1)
    return (x.float() / 255.0 - mean) / std


def build_model(pretrained=True):
    weights = MobileNet_V3_Large_Weights.IMAGENET1K_V2 if pretrained else None
    model = mobilenet_v3_large(weights=weights)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, 2)
    return model


def load_model(path, device="cpu"):
    model = build_model(pretrained=False)
    model.load_state_dict(torch.load(path, map_location=device))
    return model.to(device).eval()


@torch.no_grad()
def predict_spoof_prob(model, face_bgr):
    """P(spoof) for one BGR face crop."""
    rgb = face_to_rgb224(face_bgr)
    x = torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1)
    x = normalize(x).unsqueeze(0)
    return float(torch.softmax(model(x), dim=1)[0, 1])
