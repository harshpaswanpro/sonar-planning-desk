import pytest

from sonar.methods import LABELS, METHODS, forecast
from sonar.study import find_stretch, held, limits, misses, quantile

Y = [100, 120, 90, 150, 110, 132, 99, 165]  # 10% yearly growth with a season


def test_every_method_has_a_label():
    assert list(METHODS) == list(LABELS)


@pytest.mark.parametrize(
    ("method", "h", "expected"),
    [
        ("last_quarter", 3, 165),
        ("same_quarter_last_year", 1, 110),
        ("same_quarter_last_year", 5, 110),
        ("last_year_plus_growth", 1, 121),
        ("last_year_plus_growth", 4, 181.5),
        ("last_year_plus_half_growth", 1, 115.5),
        ("run_rate_plus_growth", 4, 181.5),
    ],
)
def test_methods_by_hand(method, h, expected):
    assert forecast(method, Y, h) == pytest.approx(expected)


def test_straight_line_follows_a_line_and_never_goes_below_zero():
    assert forecast("straight_line", list(range(10, 90, 10)), 2) == pytest.approx(100)
    assert forecast("straight_line", [80, 70, 60, 50, 40, 30, 20, 10], 4) == 0


def test_short_history_and_bad_horizon_are_refused():
    with pytest.raises(ValueError, match="at least 8"):
        forecast("last_quarter", Y[:7], 1)
    with pytest.raises(ValueError, match="1 or more"):
        forecast("last_quarter", Y, 0)


def test_a_forecast_never_sees_the_future():
    ends = [f"q{i:02d}" for i in range(20)]
    y = [100.0 + 3 * i for i in range(20)]
    changed = [*y[:15], *[9999.0] * 5]
    for method in METHODS:
        for h in (1, 4):
            a, b = dict(misses(y, ends, method, h)), dict(misses(changed, ends, method, h))
            for i in range(8 + h - 1, 15):
                assert a[ends[i]] == b[ends[i]]


def test_quantile_and_range():
    assert quantile([4, 1, 3, 2], 0.5) == 2.5
    assert limits([100.0] * 15, "last_quarter", 1, 0.8) is None  # seven past checks are too few
    assert limits([100.0] * 16, "last_quarter", 1, 0.8) == (1.0, 1.0)


def test_stretch_only_widens():
    y = [100 * (1 + 0.2 * ((i * 7) % 5 - 2) / 2) for i in range(30)]
    plain, wide = limits(y, "last_quarter", 1, 0.8), limits(y, "last_quarter", 1, 0.8, 1.5)
    assert wide[0] < plain[0] < 1 < plain[1] < wide[1]


def test_held_counts_only_the_asked_period(table):
    share, count, _ = held(table, "last_year_plus_growth", 1, 0.8, 1.0, "2023-01-01", "9")
    assert 0 < share < 1
    assert count < sum(sum(e >= "2023-01-01" for e in c.ends) for c in table.values()) + 1
    assert find_stretch(table, "last_year_plus_growth", 1, 0.8, "2023-01-01") >= 1
