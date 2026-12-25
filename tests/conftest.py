from pathlib import Path

import pytest

from sonar import data
from sonar.__main__ import settings

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def table():
    return data.load(ROOT / "data/quarters.csv")


@pytest.fixture
def cfg():
    return settings(ROOT / "config.yml")
