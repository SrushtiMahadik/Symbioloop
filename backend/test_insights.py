"""Run: python test_insights.py"""
from insights import recommend

BASE = dict(has_location=True, listings=1, requirements=1, listings_without_price=0,
            to_answer=[], to_complete=[], top_match=None, shortage=None)


def test_nothing_to_do():
    assert recommend(**BASE) == []


def test_pending_requests_come_first():
    items = recommend(**{**BASE, "to_answer": ["EX-2026-0001"], "has_location": False})
    assert items[0]["link"] == "/exchanges" and "EX-2026-0001" in items[0]["text"]
    assert items[1]["link"] == "/profile"


def test_new_company_and_zero_shortage():
    items = recommend(**{**BASE, "listings": 0, "requirements": 0, "shortage": {"material": "NBR", "shortage_kg": 0}})
    assert [i["link"] for i in items] == ["/waste"]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
