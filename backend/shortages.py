"""Current material shortages: open requirement quantity minus available listing quantity."""
from __future__ import annotations

import re

POLYMERS = ["HNBR", "NBR", "EPDM", "Silicone", "Natural rubber", "Neoprene", "Viton", "SBR", "Teflon"]
OTHER = "Any / unspecified"


def polymer_of(name: str) -> str:
    for polymer in POLYMERS:
        if re.search(rf"\b{polymer.lower()}\b", (name or "").lower()):
            return polymer
    return OTHER


def build_shortages(demand, supply) -> list[dict]:
    """demand and supply: iterables of (material name, quantity in kg)."""
    totals: dict[str, list[float]] = {}
    for column, pairs in enumerate((demand, supply)):
        for name, quantity in pairs:
            totals.setdefault(polymer_of(name), [0.0, 0.0])[column] += float(quantity or 0)
    rows = [{"material": material, "required_kg": round(d, 2), "available_kg": round(s, 2),
             "shortage_kg": round(max(0.0, d - s), 2)} for material, (d, s) in totals.items()]
    return sorted(rows, key=lambda r: (-r["shortage_kg"], r["material"]))
