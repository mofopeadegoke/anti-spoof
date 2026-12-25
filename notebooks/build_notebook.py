"""Generates notebooks/train_cnn.ipynb.

The notebook embeds src/features.py and src/cnn.py verbatim (via %%writefile), so Colab uses exactly
the same crop + preprocessing code as the PC and the app. Re-run this if either file changes:
    python notebooks/build_notebook.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INTRO = """# CNN anti-spoofing: fine-tune MobileNetV3-Large (live vs spoof)

**Run in Google Colab with a GPU:** `Runtime -> Change runtime type -> T4 GPU`, then `Runtime -> Run all`.

What it does:
1. Mounts Google Drive and unzips `MyDrive/celeba_subset.zip` to the Colab disk.
2. Uses the official train/test split. Holds out 10% of the **training subjects** as validation.
3. Crops every face with the dataset box (same `crop_face` as the LBP pipeline), resizes to 224x224 and caches it.
   **JPEG normalisation** (same as the LBP pipeline): in this dataset every live image is a JPEG at quality ~75 and
   every spoof at ~95, so a model can cheat by detecting compression. Every face is therefore re-saved as a JPEG:
   a random quality 40-80 each time it is used for training, a fixed quality 60 for validation and test (and in the app).
4. Fine-tunes ImageNet-pretrained MobileNetV3-Large for 8 epochs and keeps the epoch with the lowest **validation HTER**.
5. Picks the threshold at the equal-error point on validation, then scores the test set once.
6. Downloads `cnn_outputs.zip` (also copied to your Drive). Unzip it into the project folder on your PC: it contains
   `models/cnn_mobilenetv3.pt`, `models/cnn_threshold.json`, `outputs/cnn_test_scores.csv`, `outputs/cnn_training_curve.png`.
"""

SETUP = """# 1. Mount Drive, check the GPU, unzip the data (unzip skips files that already exist)
from google.colab import drive
drive.mount('/content/drive')
!nvidia-smi -L
!mkdir -p /content/data && unzip -q -n /content/drive/MyDrive/celeba_subset.zip -d /content/data
!ls /content/data"""

CONFIG = """# 3. Settings, imports, locate the dataset
import glob, json, random, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, roc_curve
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import v2 as T

from cnn import build_model, face_to_rgb224, jpeg_rgb, normalize
from features import JPEG_QUALITY, JPEG_TRAIN_RANGE, load_dataset_face

SEED = 42
DATA_SEARCH_DIR = '/content/data'
WORK = Path('/content/work')          # crops cache + outputs
EPOCHS, BATCH, LR, WEIGHT_DECAY = 8, 64, 1e-4, 1e-4
VAL_FRACTION = 0.10
NUM_WORKERS = 2
MAX_PER_SPLIT = None                  # debugging only: limit the number of images per split

random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
device = 'cuda' if torch.cuda.is_available() else 'cpu'
use_amp = device == 'cuda'
print('device:', device, torch.cuda.get_device_name(0) if use_amp else '')
(WORK / 'models').mkdir(parents=True, exist_ok=True)
(WORK / 'outputs').mkdir(parents=True, exist_ok=True)

found = glob.glob(f'{DATA_SEARCH_DIR}/**/metas/intra_test/train_label.json', recursive=True)
assert found, 'Could not find metas/intra_test/train_label.json inside the unzipped data'
ROOT = Path(found[0]).parents[2]      # .../CelebA_Spoof
print('dataset root:', ROOT)"""

SPLITS = """# 4. Image lists: official split, only images that exist on disk; validation = 10% of training SUBJECTS
def load_split(split):
    labels = json.loads((ROOT / 'metas' / 'intra_test' / f'{split}_label.json').read_text())
    rows = [(p, p.split('/')[2], int(v[40] > 0), int(v[40]))
            for p, v in labels.items() if (ROOT / p).exists()]
    return pd.DataFrame(rows, columns=['path', 'subject', 'label', 'spoof_type'])

train_all, test_df = load_split('train'), load_split('test')
if MAX_PER_SPLIT:
    train_all = train_all.sample(MAX_PER_SPLIT, random_state=SEED)
    test_df = test_df.sample(MAX_PER_SPLIT, random_state=SEED)

subjects = np.array(sorted(train_all.subject.unique()))
rng = np.random.RandomState(SEED)
val_subjects = set(rng.choice(subjects, int(round(len(subjects) * VAL_FRACTION)), replace=False))
is_val = train_all.subject.isin(val_subjects)
train_df = train_all[~is_val].reset_index(drop=True)
val_df = train_all[is_val].reset_index(drop=True)
test_df = test_df.reset_index(drop=True)

for name, d in [('train', train_df), ('val', val_df), ('test', test_df)]:
    print(f'{name:5s}: {len(d):6d} images  ({(d.label == 0).sum()} live, {(d.label == 1).sum()} spoof, '
          f'{d.subject.nunique()} subjects)')
assert not set(train_df.subject) & set(val_df.subject)"""

CACHE = """# 5. Crop all faces once (dataset box, same crop_face as LBP) -> 224x224 RGB, cached on disk.
#    The cache holds RAW crops (no JPEG yet): the JPEG step is applied when an image is loaded (cell 6).
def cache_crops(df, name):
    path = WORK / f'{name}_crops.npy'
    if path.exists():
        arr = np.load(path, mmap_mode='r')
        if len(arr) == len(df):
            print(f'{name}: using cache {arr.shape}')
            return arr
    arr = np.lib.format.open_memmap(path, mode='w+', dtype=np.uint8, shape=(len(df), 224, 224, 3))
    paths = list(df.path)

    def work(i):
        face = load_dataset_face(ROOT / paths[i])
        assert face is not None, paths[i]
        arr[i] = face_to_rgb224(face, jpeg_quality=None)

    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, range(len(paths))))
    arr.flush()
    print(f'{name}: cached {len(paths)} crops in {time.time() - t0:.0f}s')
    return np.load(path, mmap_mode='r')

train_crops = cache_crops(train_df, 'train')
val_crops = cache_crops(val_df, 'val')
test_crops = cache_crops(test_df, 'test')"""

DATA = """# 6. Datasets. Augmentation for training only: flip, small resized crop, slight brightness/contrast.
#    No hue/saturation jitter: colour cues matter for spoof detection.
#    Then the JPEG step: training = random quality in JPEG_TRAIN_RANGE (new draw every time),
#    validation/test = fixed JPEG_QUALITY, exactly as in the app.
train_tf = T.Compose([
    T.RandomResizedCrop(224, scale=(0.85, 1.0), ratio=(0.9, 1.1), antialias=True),
    T.RandomHorizontalFlip(),
    T.ColorJitter(brightness=0.15, contrast=0.15),
])

class FaceDataset(Dataset):
    def __init__(self, crops, labels, transform=None, random_jpeg=False):
        self.crops, self.labels, self.transform = crops, np.asarray(labels), transform
        self.random_jpeg = random_jpeg
    def __len__(self):
        return len(self.labels)
    def __getitem__(self, i):
        x = torch.from_numpy(np.array(self.crops[i])).permute(2, 0, 1)   # uint8, 3x224x224
        if self.transform is not None:
            x = self.transform(x)
        if self.random_jpeg:
            q = int(torch.randint(JPEG_TRAIN_RANGE[0], JPEG_TRAIN_RANGE[1] + 1, ()))
        else:
            q = JPEG_QUALITY
        x = torch.from_numpy(jpeg_rgb(x.permute(1, 2, 0).numpy(), q)).permute(2, 0, 1)
        return normalize(x), int(self.labels[i])

loader_args = dict(batch_size=BATCH, num_workers=NUM_WORKERS, pin_memory=use_amp)
train_loader = DataLoader(FaceDataset(train_crops, train_df.label, train_tf, random_jpeg=True), shuffle=True,
                          generator=torch.Generator().manual_seed(SEED), **loader_args)
val_loader = DataLoader(FaceDataset(val_crops, val_df.label), shuffle=False, **loader_args)
test_loader = DataLoader(FaceDataset(test_crops, test_df.label), shuffle=False, **loader_args)
print(len(train_loader), 'training batches per epoch')"""

TRAIN = """# 7. Fine-tune MobileNetV3-Large. Keep the epoch with the lowest validation HTER.
def eer_threshold(y, spoof_prob):
    \"\"\"Threshold on P(spoof) where FAR (spoof accepted as live) = FRR (live rejected).\"\"\"
    fpr, tpr, thr = roc_curve(y, spoof_prob)
    far, frr = 1 - tpr, fpr
    i = np.argmin(np.abs(far - frr))
    return float(min(thr[i], 1.0)), float(far[i]), float(frr[i])

@torch.no_grad()
def predict(model, loader):
    model.eval()
    out = []
    for x, _ in loader:
        with torch.autocast(device_type=device, dtype=torch.float16, enabled=use_amp):
            logits = model(x.to(device, non_blocking=True))
        out.append(torch.softmax(logits.float(), 1)[:, 1].cpu())
    return torch.cat(out).numpy()

model = build_model(pretrained=True).to(device)
optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS * len(train_loader))
scaler = torch.amp.GradScaler('cuda', enabled=use_amp)
criterion = nn.CrossEntropyLoss()
y_val = val_df.label.values

history, best_hter = [], float('inf')
for epoch in range(1, EPOCHS + 1):
    model.train()
    t0, loss_sum, n = time.time(), 0.0, 0
    for x, y in train_loader:
        x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device, dtype=torch.float16, enabled=use_amp):
            loss = criterion(model(x), y)
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()
        loss_sum += loss.item() * len(y); n += len(y)

    p_val = predict(model, val_loader)
    thr, far, frr = eer_threshold(y_val, p_val)
    hter = (far + frr) / 2
    acc = float(((p_val >= thr).astype(int) == y_val).mean())
    auc = roc_auc_score(y_val, p_val)
    history.append(dict(epoch=epoch, train_loss=loss_sum / n, val_acc=acc, val_hter=hter, val_auc=auc))
    mark = ''
    if hter < best_hter:
        best_hter, mark = hter, '  <- best, saved'
        torch.save(model.state_dict(), WORK / 'models' / 'cnn_mobilenetv3.pt')
        (WORK / 'models' / 'cnn_threshold.json').write_text(json.dumps(dict(
            threshold=thr, best_epoch=epoch, val_hter=hter, val_far=far, val_frr=frr, val_acc=acc, val_auc=auc,
            note='predict SPOOF if P(spoof) >= threshold'), indent=2))
    print(f'epoch {epoch}/{EPOCHS}  train loss {loss_sum / n:.4f}  val acc {acc:.4f}  '
          f'val HTER {hter:.4f}  val AUC {auc:.4f}  ({time.time() - t0:.0f}s){mark}')"""

PLOT = """# 8. Training curve -> outputs/cnn_training_curve.png
h = pd.DataFrame(history)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
a1.plot(h.epoch, h.train_loss, 'o-')
a1.set(title='Training loss', xlabel='epoch', ylabel='cross-entropy')
a2.plot(h.epoch, h.val_acc, 'o-', label='val accuracy')
a2.plot(h.epoch, h.val_hter, 'o-', label='val HTER')
a2.axvline(h.loc[h.val_hter.idxmin(), 'epoch'], color='gray', ls='--', label='best epoch')
a2.set(title='Validation', xlabel='epoch')
a2.legend()
fig.tight_layout()
fig.savefig(WORK / 'outputs' / 'cnn_training_curve.png', dpi=150)
plt.show()"""

TEST = """# 9. Test set: load the best checkpoint, score every test image once, save the scores for evaluate.py
model.load_state_dict(torch.load(WORK / 'models' / 'cnn_mobilenetv3.pt', map_location=device))
thr_info = json.loads((WORK / 'models' / 'cnn_threshold.json').read_text())
p_test = predict(model, test_loader)
pd.DataFrame(dict(path=test_df.path, spoof_type=test_df.spoof_type, spoof_probability=p_test)).to_csv(
    WORK / 'outputs' / 'cnn_test_scores.csv', index=False)

y_test, thr = test_df.label.values, thr_info['threshold']
pred = (p_test >= thr).astype(int)
far = ((pred == 0) & (y_test == 1)).sum() / (y_test == 1).sum()
frr = ((pred == 1) & (y_test == 0)).sum() / (y_test == 0).sum()
print(f"best epoch {thr_info['best_epoch']}, threshold {thr:.4f} (chosen on validation)")
print(f'TEST (for info; the full comparison is in evaluate.py): acc {(pred == y_test).mean():.4f}  '
      f'FAR {far:.4f}  FRR {frr:.4f}  HTER {(far + frr) / 2:.4f}  AUC {roc_auc_score(y_test, p_test):.4f}')"""

DOWNLOAD = """# 10. Pack the 4 output files (no dataset images), copy to Drive and download
files_out = ['models/cnn_mobilenetv3.pt', 'models/cnn_threshold.json',
             'outputs/cnn_test_scores.csv', 'outputs/cnn_training_curve.png']
with zipfile.ZipFile('/content/cnn_outputs.zip', 'w') as z:
    for f in files_out:
        z.write(WORK / f, f)
!cp /content/cnn_outputs.zip /content/drive/MyDrive/cnn_outputs.zip
print('Saved to Drive: MyDrive/cnn_outputs.zip  -> unzip it into the anti-spoof project folder')
from google.colab import files
files.download('/content/cnn_outputs.zip')"""


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.splitlines(keepends=True)}


def main():
    cells = [md(INTRO), code(SETUP)]
    for name in ["features.py", "cnn.py"]:
        cells.append(code(f"%%writefile {name}\n# copied verbatim from src/{name} by notebooks/build_notebook.py\n"
                          + (ROOT / "src" / name).read_text()))
    cells += [code(CONFIG), code(SPLITS), code(CACHE), code(DATA), code(TRAIN), code(PLOT), code(TEST),
              code(DOWNLOAD)]
    nb = {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                       "kernelspec": {"name": "python3", "display_name": "Python 3"},
                       "language_info": {"name": "python"}}}
    out = ROOT / "notebooks" / "train_cnn.ipynb"
    out.write_text(json.dumps(nb, indent=1))
    print("wrote", out.relative_to(ROOT), f"({len(cells)} cells)")


if __name__ == "__main__":
    main()
