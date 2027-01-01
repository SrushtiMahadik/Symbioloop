"""Tests for the NBR grade quality check. Run: python test_quality.py"""
from statistics import median

import quality


def _typical(grade):
    data = quality.grades()[grade]
    return {p["name"]: median(row[i] for row in data["rows"]) for i, p in enumerate(data["parameters"])}


def test_grades_have_their_own_parameters():
    counts = {name: len(g["parameters"]) for name, g in quality.grades().items()}
    assert counts == {"APCOFLEX N 745": 9, "APCOFLEX N1110": 2}, counts


def test_typical_values_pass():
    for grade in quality.grades():
        result = quality.check(grade, _typical(grade))
        assert result["overall"] == "Within specification"
        assert result["pattern_check"]["unusual"] is False


def test_value_outside_limit_fails():
    values = {**_typical("APCOFLEX N 745"), "Ash Content": 5}
    result = quality.check("APCOFLEX N 745", values)
    assert result["overall"] == "Out of specification"
    assert [r["name"] for r in result["results"] if r["status"] == "Fail"] == ["Ash Content"]


def test_missing_values_are_not_passed():
    result = quality.check("APCOFLEX N 745", {"Ash Content": 0.2})
    assert result["overall"] == "Incomplete" and result["pattern_check"]["checked"] is False


def test_bad_input_is_rejected():
    for grade, values in [("Unknown", {"Ash Content": 1}), ("APCOFLEX N 745", {}),
                          ("APCOFLEX N 745", {"Ash Content": "abc"}), ("APCOFLEX N 745", {"Ash Content": "nan"})]:
        try:
            quality.check(grade, values)
        except ValueError:
            continue
        raise AssertionError((grade, values))


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
