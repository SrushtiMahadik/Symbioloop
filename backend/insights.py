"""Rule-based next steps for one company. No AI model: each line comes from a clear condition."""
from __future__ import annotations


def recommend(*, has_location: bool, listings: int, requirements: int, listings_without_price: int,
              to_answer: list[str], to_complete: list[str], top_match: dict | None, shortage: dict | None) -> list[dict]:
    """Most urgent first. Each item: {"text", "link"}."""
    items = []

    def add(text, link):
        items.append({"text": text, "link": link})

    if to_answer:
        add(f"Accept or reject {len(to_answer)} pending request(s): {', '.join(to_answer[:3])}.", "/exchanges")
    if to_complete:
        add(f"Mark completed once material is received: {', '.join(to_complete[:3])}.", "/exchanges")
    if top_match:
        add(f"Review your best match: {top_match['material_type']} with score {top_match['compatibility_score']:g} out of 100.", "/matches")
    if not listings and not requirements:
        add("Add a waste listing or a material requirement to start getting matches.", "/waste")
    if not has_location:
        add("Add latitude and longitude so matches can score distance.", "/profile")
    if listings_without_price:
        add(f"Add a price to {listings_without_price} listing(s) to improve their match score.", "/waste")
    if shortage and shortage["shortage_kg"] > 0:
        add(f"{shortage['material']} is short by {shortage['shortage_kg']:g} kg on the platform. Suppliers with this material can list it.", "/forecast")
    return items
