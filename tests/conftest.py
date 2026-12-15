import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def small(tmp_path_factory):
    from ghdig.sample import make_sample
    out = tmp_path_factory.mktemp("hours")
    truth = make_sample(out, users=400, repos=80, days=30, seed=7)
    return out, truth
