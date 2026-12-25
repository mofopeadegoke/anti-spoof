"""Download the trained models into models/ (once) from the project's GitHub release.

The app package is kept small (under 20 MB) by leaving the large model files out; app.py
calls ensure_models() at start-up, which downloads any missing file and checks its SHA-256.
Run by hand:  python src/download_models.py
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

# GitHub release that holds the model files (set when the release is published)
RELEASE_URL = "https://github.com/mofopeadegoke/anti-spoof/releases/download/models-v7"

# file -> SHA-256 of the exact file used for the results in the report
MODEL_FILES = {
    "cnn_mobilenetv3.pt": "111081139a8daee52487a5fb9bae06d98ac0a07f4fc80176526969fa74996ce3",
    "color_lbp_svm.joblib": "2fdf19a48a98f470588c27e2b2647ab5272f47065a29c50a316ffe5b1d875060",
    "color_lpq_svm.joblib": "e97f0e93995568fc0412ad78456f686080886cd26890636b896dfa3964c09775",
    "gray_lbp_svm.joblib": "eda3931584446ec629618812fe8b0d0bb3bf8e33c689addd0d861c28bc7a0faa",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(name, models_dir=MODELS_DIR, base_url=RELEASE_URL):
    """Download one model file, show progress, check its SHA-256, then move it into place."""
    dest = Path(models_dir) / name
    tmp = dest.with_suffix(dest.suffix + ".part")
    url = f"{base_url}/{name}"
    print(f"Downloading {name} ...", flush=True)

    def progress(blocks, block_size, total):
        if total > 0:
            done = min(blocks * block_size, total)
            print(f"\r  {done / 1e6:5.1f} / {total / 1e6:5.1f} MB", end="", flush=True)

    urllib.request.urlretrieve(url, tmp, reporthook=progress)
    print()
    if sha256(tmp) != MODEL_FILES[name]:
        tmp.unlink()
        raise RuntimeError(f"{name}: download is corrupted (SHA-256 mismatch). Please run the app again.")
    tmp.replace(dest)


def ensure_models(models_dir=MODELS_DIR, base_url=RELEASE_URL):
    """Download every model file that is not in models/ yet. Returns the names downloaded."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    missing = [n for n in MODEL_FILES if not (models_dir / n).exists()]
    if missing:
        print(f"First run: downloading {len(missing)} model file(s) (about 92 MB, only once).")
    for name in missing:
        download(name, models_dir, base_url)
    return missing


if __name__ == "__main__":
    try:
        got = ensure_models()
        print("All models present." if not got else f"Downloaded: {', '.join(got)}")
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Download failed: {e}\nDownload the files by hand from {RELEASE_URL.rsplit('/download', 1)[0]}"
                 f" and put them in {MODELS_DIR}")
