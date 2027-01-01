"""NBR grade quality check: certificate limits (rules) plus Isolation Forest (unusual results).

The dataset is synthetic. The forest only says how typical a result is; it is not a pass/fail model.
"""
from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path

from sklearn.ensemble import IsolationForest

DATA_PATH = Path(__file__).resolve().parent / "data" / "symbioloop_synthetic_dataset.csv"


@lru_cache(maxsize=1)
def grades() -> dict:
    """{grade: {"parameters": [...], "rows": [[values]]}} read from the dataset."""
    with DATA_PATH.open(encoding="utf-8-sig", newline="") as handle:
        records = list(csv.DictReader(handle))
    names = [key[: -len(" Result")] for key in records[0] if key.endswith(" Result")]
    out = {}
    for grade in sorted({r["Product"] for r in records}):
        rows = [r for r in records if r["Product"] == grade]
        used = [n for n in names if all(r[f"{n} Result"].strip() for r in rows)]
        parameters = [
            {"name": n, "unit": rows[0][f"{n} UOM"], "min": float(rows[0][f"{n} Min Spec"]), "max": float(rows[0][f"{n} Max Spec"])}
            for n in used
        ]
        out[grade] = {"parameters": parameters, "rows": [[float(r[f"{n} Result"]) for n in used] for r in rows]}
    return out


@lru_cache(maxsize=None)
def _forest(grade: str) -> IsolationForest:
    return IsolationForest(n_estimators=200, contamination=0.05, random_state=42).fit(grades()[grade]["rows"])


def check(grade: str, values: dict) -> dict:
    """Compare entered values with the limits. Raises ValueError for bad input."""
    if grade not in grades():
        raise ValueError("Unknown grade")
    results, entered = [], []
    for p in grades()[grade]["parameters"]:
        raw = values.get(p["name"])
        if raw is None or str(raw).strip() == "":
            results.append({**p, "value": None, "status": "Not tested"})
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"{p['name']} must be a number")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{p['name']} must be zero or more")
        entered.append(value)
        results.append({**p, "value": value, "status": "Pass" if p["min"] <= value <= p["max"] else "Fail"})
    if not entered:
        raise ValueError("Enter at least one test result")

    complete = len(entered) == len(results)
    if any(r["status"] == "Fail" for r in results):
        overall = "Out of specification"
    else:
        overall = "Within specification" if complete else "Incomplete"

    if complete:
        unusual = bool(_forest(grade).predict([entered])[0] == -1)
        pattern = {"checked": True, "unusual": unusual,
                   "message": "Unusual compared with the synthetic data" if unusual else "Typical of the synthetic data"}
    else:
        pattern = {"checked": False, "unusual": None, "message": "Enter every result to run the pattern check"}
    return {"grade": grade, "overall": overall, "results": results, "pattern_check": pattern,
            "note": "Limits come from the certificate-based dataset. The pattern check is trained on synthetic data."}
