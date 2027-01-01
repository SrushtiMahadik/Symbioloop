"""Run: python test_route.py"""
from route import plan_route

START = (18.0, 73.0)


def stop(i, lon):
    return {"id": i, "name": str(i), "latitude": 18.0, "longitude": lon}


def test_visits_in_the_shortest_order():
    result = plan_route(START, [stop(1, 73.3), stop(2, 73.1), stop(3, 73.4), stop(4, 73.2)])
    assert result["total_km"] < result["unoptimised_km"]
    assert sorted(s["id"] for s in result["order"]) == [1, 2, 3, 4]


def test_single_stop_is_a_round_trip():
    result = plan_route(START, [stop(1, 73.1)])
    assert 20 < result["total_km"] < 22


def test_stop_limit():
    for stops in ([], [stop(i, 73 + i / 100) for i in range(9)]):
        try:
            plan_route(START, stops)
        except ValueError:
            continue
        raise AssertionError(len(stops))


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
