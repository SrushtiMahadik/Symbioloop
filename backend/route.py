"""Pickup route: start at the company, visit each stop once, return to the start.

Distances are straight-line. Every visiting order is tried, so the result is the shortest
order for straight-line distance (not necessarily the shortest by road).
"""
from __future__ import annotations

from itertools import permutations

from matching import haversine_distance_km

MAX_STOPS = 8  # 8 stops = 40,320 orders, still fast


def plan_route(start: tuple[float, float], stops: list[dict]) -> dict:
    """stops: [{"id", "name", "latitude", "longitude"}]."""
    if not 1 <= len(stops) <= MAX_STOPS:
        raise ValueError(f"Choose 1 to {MAX_STOPS} stops")

    def length(order) -> float:
        points = [start] + [(s["latitude"], s["longitude"]) for s in order] + [start]
        return sum(haversine_distance_km(*a, *b) for a, b in zip(points, points[1:]))

    best = min(permutations(stops), key=length)
    return {"order": list(best), "total_km": round(length(best), 2), "unoptimised_km": round(length(stops), 2)}
