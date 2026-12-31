"""Rule-based matching weights, scoring, and ranking helpers for SymbioLoop."""
from __future__ import annotations

import math
from typing import Optional

# Single place to adjust match scoring weights (total = 100).
MATCH_WEIGHTS: dict[str, int] = {
    "quantity": 40,
    "price": 30,
    "distance": 30,
}

# Straight-line distance at which the distance factor drops to 0 points.
MAX_DISTANCE_KM: float = 500.0


def haversine_distance_km(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
) -> Optional[float]:
    """Straight-line great-circle distance in km, or None if any coordinate is missing."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def format_price_label(price_per_kg: Optional[float]) -> str:
    if price_per_kg is None:
        return "Price not given"
    return f"₹{price_per_kg:g}/kg"


def format_distance_label(distance_km: Optional[float]) -> str:
    if distance_km is None:
        return "Location not given"
    return f"{round(distance_km, 2):g} km (straight-line distance)"


def score_match(
    available_kg: float,
    required_kg: float,
    price_per_kg: Optional[float],
    min_price_for_requirement: Optional[float],
    distance_km: Optional[float],
    weights: Optional[dict[str, int]] = None,
) -> dict:
    """Score a compatible match out of the sum of weights (default 100).

    Missing price or distance factors are NOT re-normalized: they earn 0 points
    out of their weight and carry explicit "Price not given" / "Location not given"
    labels so incomplete listings never outrank complete ones because data is missing.
    """
    w = weights if weights is not None else MATCH_WEIGHTS
    max_total = sum(w.values())

    qty_exchange = min(available_kg, required_kg)
    qty_ratio = qty_exchange / max(available_kg, required_kg) if max(available_kg, required_kg) > 0 else 0.0
    qty_ratio = max(0.0, min(1.0, qty_ratio))
    qty_points = round(qty_ratio * w["quantity"], 1)

    if price_per_kg is None or price_per_kg <= 0 or min_price_for_requirement is None or min_price_for_requirement <= 0:
        price_points = 0.0
        price_status = "Price not given"
        price_available = False
    else:
        price_ratio = max(0.0, min(1.0, min_price_for_requirement / price_per_kg))
        price_points = round(price_ratio * w["price"], 1)
        price_status = format_price_label(price_per_kg)
        price_available = True

    if distance_km is None:
        dist_points = 0.0
        dist_status = "Location not given"
        dist_available = False
    else:
        dist_ratio = max(0.0, min(1.0, 1.0 - (distance_km / MAX_DISTANCE_KM)))
        dist_points = round(dist_ratio * w["distance"], 1)
        dist_status = format_distance_label(distance_km)
        dist_available = True

    total_score = round(qty_points + price_points + dist_points, 1)

    return {
        "compatibility_score": total_score,
        "max_score": max_total,
        "suggested_quantity_kg": qty_exchange,
        "price_per_kg": round(price_per_kg, 2) if price_per_kg is not None else None,
        "price_label": price_status,
        "distance_km": round(distance_km, 2) if distance_km is not None else None,
        "distance_label": dist_status,
        "score_breakdown": {
            "quantity": {
                "label": "Quantity fit",
                "points": qty_points,
                "weight": w["quantity"],
                "available": True,
                "display": f"{qty_exchange:g} kg exchangeable",
            },
            "price": {
                "label": "Price",
                "points": price_points,
                "weight": w["price"],
                "available": price_available,
                "display": price_status,
            },
            "distance": {
                "label": "Straight-line distance",
                "points": dist_points,
                "weight": w["distance"],
                "available": dist_available,
                "display": dist_status,
            },
        },
        "weights": dict(w),
    }


def rank_matches(items: list[dict], limit: int = 100) -> list[dict]:
    """Rank scored matches highest-first with deterministic tie-breakers."""
    ranked = sorted(
        items,
        key=lambda x: (
            -x["compatibility_score"],
            x["price_per_kg"] is None,
            x["price_per_kg"] if x["price_per_kg"] is not None else float("inf"),
            x["distance_km"] is None,
            x["distance_km"] if x["distance_km"] is not None else float("inf"),
            x["waste_id"],
            x["requirement_id"],
        ),
    )[:limit]
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx
    return ranked
