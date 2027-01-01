"""Scoring and ranking tests for matching.py (no database needed)."""
from matching import score_match, rank_matches, haversine_distance_km

def full_marks():
    s = score_match(100, 100, 20, 20, 0)
    assert s["compatibility_score"] == 100, s

def missing_data_earns_nothing():
    s = score_match(100, 100, None, None, None)
    assert s["compatibility_score"] == 40 and s["price_label"] == "Price not given", s

def cheaper_and_nearer_ranks_first():
    far = {**score_match(100, 100, 40, 20, 300), "waste_id": 1, "requirement_id": 1}
    near = {**score_match(100, 100, 20, 20, 10), "waste_id": 2, "requirement_id": 1}
    assert [m["waste_id"] for m in rank_matches([far, near])] == [2, 1]

def distance():
    assert 110 < haversine_distance_km(18, 73, 19, 73) < 112
    assert haversine_distance_km(None, 73, 19, 73) is None

if __name__ == "__main__":
    for test in (full_marks, missing_data_earns_nothing, cheaper_and_nearer_ranks_first, distance):
        test(); print("ok", test.__name__)
