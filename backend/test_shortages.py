"""Run: python test_shortages.py"""
from shortages import build_shortages


def test_shortage_is_demand_minus_supply():
    rows = build_shortages([("NBR rubber", 300), ("EPDM rubber", 50)], [("NBR Moulding flash", 100), ("EPDM scrap", 80)])
    by = {r["material"]: r for r in rows}
    assert by["NBR"]["shortage_kg"] == 200 and by["EPDM"]["shortage_kg"] == 0
    assert rows[0]["material"] == "NBR"


def test_hnbr_is_not_counted_as_nbr():
    rows = build_shortages([("HNBR rubber", 10)], [("NBR scrap", 10)])
    assert {r["material"]: r["shortage_kg"] for r in rows} == {"HNBR": 10, "NBR": 0}


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
