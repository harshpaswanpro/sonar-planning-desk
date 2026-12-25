import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from sonar import desk, reports, site
from sonar.__main__ import main
from sonar.collect import build
from sonar.data import Company
from sonar.study import study

ROOT = Path(__file__).parents[1]


def saved():
    return json.loads((ROOT / "reports/results.json").read_text(encoding="utf-8"))


def rounded(value):
    """Python versions add floats in slightly different ways, so compare to nine decimals."""
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [rounded(v) for v in value]
    return round(value, 9) if isinstance(value, float) else value


def test_quarter_names_handle_year_end_and_52_week_calendars():
    assert desk.next_ends("2026-10-31") == ["Jan 2027", "Apr 2027", "Jul 2027", "Oct 2027"]
    assert desk.next_ends("2026-05-01", 1) == ["Jul 2026"]
    assert desk.next_ends("2026-12-31", 1) == ["Mar 2027"]


def test_outlook_point_is_inside_its_range(table, cfg):
    for c in table.values():
        for r in desk.outlook(c, cfg):
            assert r["low"] < r["point"] < r["high"]


def test_review_uses_only_earlier_quarters(table, cfg):
    before = {r["company"]: (r["near"], r["far"]) for r in desk.review(table, cfg)}
    copy = {k: Company(c.ends, [*c.revenue[:-1], c.revenue[-1] * 3], c.inventory) for k, c in table.items()}
    assert {r["company"]: (r["near"], r["far"]) for r in desk.review(copy, cfg)} == before


def test_cash_by_hand(cfg):
    c = Company(["a", "b"], [910.0, 910.0], [300.0, 500.0])
    row = desk.cash({"A": c}, cfg)[0]
    assert (row["days"], row["lean"], row["held"]) == pytest.approx((50, 30, 200))


def test_what_if(table):
    c = table["HPE"]
    rows = desk.what_if(c, 0.10, 91)
    assert rows[0]["sales"] == pytest.approx(c.revenue[-4] * 1.1)
    assert rows[0]["stock"] == pytest.approx(rows[0]["sales"])
    with pytest.raises(ValueError, match="-100%"):
        desk.what_if(c, -1)
    with pytest.raises(ValueError, match="days"):
        desk.what_if(c, 0.1, -3)


def test_saved_results_match_the_data(table, cfg):
    assert rounded(study(table, cfg)) == rounded(saved())


def test_config_uses_what_the_study_found(cfg):
    result = saved()
    assert cfg["method"] == result["method"]
    assert cfg["range"]["stretch"] == [r["stretch"] for r in result["ranges"].values()]


def test_workbook_and_note(tmp_path, table, cfg):
    out = tmp_path / "w.xlsx"
    reports.workbook(table, saved(), cfg, out)
    book = load_workbook(out)
    assert book.sheetnames == ["Outlook", "Stock and cash", "Last quarter", "Method test", "HPE quarters"]
    assert book["HPE quarters"]["B2"].value == table["HPE"].revenue[0]
    assert book["Outlook"]["C7"].value == "=B7*(1+$B$4)"
    assert "Next four quarters" in reports.note(table, saved(), cfg)


def test_page_holds_the_data_and_no_outside_scripts(table, cfg):
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    assert "/*DATA*/null" not in page
    assert "<script src" not in page
    assert json.dumps(site.page_data(table, saved(), cfg), separators=(",", ":")) in page


def test_collect_splits_the_year_into_quarters(tmp_path):
    def fact(start, end, value):
        return {"start": start, "end": end, "val": value * 1e6, "filed": "2026-02-01", "form": "10-K"}

    rows = [
        fact("2025-01-01", "2025-03-31", 10),
        fact("2025-04-01", "2025-06-30", 11),
        fact("2025-07-01", "2025-09-30", 12),
        fact("2025-01-01", "2025-09-30", 33),
        fact("2025-01-01", "2025-12-31", 47),
    ]
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": rows}}}}}
    source, out = tmp_path / "facts.json", tmp_path / "q.csv"
    source.write_text(json.dumps({"CSCO": facts}), encoding="utf-8")
    assert build(source, out) == 4
    assert out.read_text(encoding="utf-8").splitlines()[-1].startswith("CSCO,2025-12-31,14")


@pytest.mark.parametrize("command", [["outlook"], ["review"], ["cash"], ["what-if", "20"], ["--company", "CSCO", "outlook"]])
def test_commands_run(command, capsys):
    assert main(["--config", str(ROOT / "config.yml"), *command]) == 0
    assert capsys.readouterr().out


def test_unknown_company_is_a_clear_error(caplog):
    assert main(["--config", str(ROOT / "config.yml"), "--company", "ZZZ", "outlook"]) == 1
    assert "choose from" in caplog.text
