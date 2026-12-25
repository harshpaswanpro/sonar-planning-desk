import json
from pathlib import Path

import pytest

from sonar import data

ROOT = Path(__file__).parents[1]
HEAD = "company,quarter_end,revenue_musd,inventory_musd\n"


def write(tmp_path, body, head=HEAD):
    path = tmp_path / "q.csv"
    path.write_text(head + body, encoding="utf-8")
    return path


def test_real_file_is_complete():
    table = data.load(ROOT / "data/quarters.csv")
    assert set(table) == {"HPE", "DELL", "CSCO", "NTAP", "ANET", "SMCI"}
    assert sum(len(c.ends) for c in table.values()) == json.loads((ROOT / "reports/results.json").read_text(encoding="utf-8"))["quarters"]


def test_blank_stock_is_kept_as_unknown(tmp_path):
    table = data.load(write(tmp_path, "A,2026-03-31,10,\nA,2026-06-30,11,4\n"))
    assert table["A"].inventory == [None, 4.0]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("A,2026-03-31,0,1\n", "above zero"),
        ("A,2026-03-31,-5,1\n", "above zero"),
        ("A,2026-03-31,,1\n", "above zero"),
        ("A,2026-03-31,ten,1\n", "not a number"),
        ("A,31/03/2026,10,1\n", "must look like"),
        ("A,2026-03-31,10,1\nA,2026-03-31,10,1\n", "repeated"),
        ("A,2026-06-30,10,1\nA,2026-03-31,10,1\n", "out of order"),
        ("A,2025-12-31,10,1\nA,2026-06-30,10,1\n", "missing"),
        ("", "no rows"),
    ],
)
def test_bad_rows_are_refused(tmp_path, body, message):
    with pytest.raises(ValueError, match=message):
        data.load(write(tmp_path, body))


def test_missing_column_is_named(tmp_path):
    with pytest.raises(ValueError, match="revenue_musd"):
        data.load(write(tmp_path, "A,2026-03-31\n", "company,quarter_end\n"))
