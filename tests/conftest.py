"""Shared test setup. Tests never need dataset images: faces are synthetic.
Tests marked `needs_data` run only when the (git-ignored) data/ folder is present."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
HAS_DATA = (ROOT / "data" / "subset.csv").exists()


def pytest_configure(config):
    config.addinivalue_line("markers", "needs_data: needs the local, git-ignored dataset")
    config.addinivalue_line("markers", "req(id): requirement this test verifies")


def pytest_collection_modifyitems(config, items):
    skip = pytest.mark.skip(reason="dataset not present (data/ is git-ignored)")
    for item in items:
        if "needs_data" in item.keywords and not HAS_DATA:
            item.add_marker(skip)


@pytest.fixture
def face():
    """A synthetic 'face' crop: smooth skin-like colour + texture, 180x160 BGR, reproducible."""
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:180, 0:160]
    base = np.stack([90 + 30 * np.sin(xx / 15), 130 + 20 * np.cos(yy / 20), 180 + 0 * xx], axis=-1)
    img = base + rng.normal(0, 12, base.shape)
    return np.clip(img, 0, 255).astype(np.uint8)
