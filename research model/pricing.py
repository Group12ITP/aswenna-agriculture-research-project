"""
Tiered (bulk-discount) pricing engine for SO2.  Pure Python - no ML.
Modes:
  all_units    - the unit price of the highest tier reached applies to the WHOLE quantity
                 (creates price steps: buying slightly more can cost less in total)
  incremental  - each band is priced at its own rate (marginal / progressive)
Tier prices live in tiers.json so they can be edited without touching code.
"""
import json
from pathlib import Path

TIERS_PATH = Path(__file__).parent / "tiers.json"


def load_tiers(path=TIERS_PATH):
    cfg = json.loads(Path(path).read_text())
    for sname, s in cfg["suppliers"].items():
        for item, c in s["items"].items():
            ts = sorted(c["tiers"], key=lambda t: t["min_qty"])
            if not ts or ts[0]["min_qty"] != 0:
                raise ValueError(f"{sname}.{item}: first tier must start at min_qty 0")
            if c["mode"] not in ("all_units", "incremental"):
                raise ValueError(f"{sname}.{item}: mode must be all_units or incremental")
            c["tiers"] = ts
    return cfg


def _cost(qty, c):
    if qty <= 0:
        return 0.0
    ts = c["tiers"]
    if c["mode"] == "all_units":
        price = [t for t in ts if t["min_qty"] <= qty][-1]["unit_price"]
        return qty * price
    total = 0.0
    for i, t in enumerate(ts):
        upper = ts[i + 1]["min_qty"] if i + 1 < len(ts) else float("inf")
        if qty > t["min_qty"]:
            total += (min(qty, upper) - t["min_qty"]) * t["unit_price"]
    return total


def price_item(qty, c):
    qty = max(0.0, float(qty))
    cost = _cost(qty, c)
    ts = c["tiers"]
    reached = [i for i, t in enumerate(ts) if t["min_qty"] <= qty][-1]
    list_cost = qty * ts[0]["unit_price"]
    out = {
        "quantity": round(qty, 1), "unit": c["unit"], "mode": c["mode"],
        "tier_reached": reached + 1, "tier_unit_price": ts[reached]["unit_price"],
        "effective_unit_price": round(cost / qty, 2) if qty else ts[0]["unit_price"],
        "cost_rs": round(cost), "list_price_cost_rs": round(list_cost),
        "discount_saving_rs": round(list_cost - cost), "next_tier": None,
    }
    if reached + 1 < len(ts):
        nt = ts[reached + 1]
        at_threshold = _cost(nt["min_qty"], c)
        out["next_tier"] = {
            "min_qty": nt["min_qty"], "unit_price": nt["unit_price"],
            "extra_qty_needed": round(nt["min_qty"] - qty, 1),
            "cost_at_threshold_rs": round(at_threshold),
            "extra_cost_rs": round(at_threshold - cost),
            "total_would_be_lower": bool(at_threshold < cost),
        }
    return out


def price_basket(quantities, supplier_cfg):
    """quantities: {"seed": kg, "urea": kg, ...}; items missing from the supplier are skipped."""
    items = {}
    for name, qty in quantities.items():
        if qty is None or name not in supplier_cfg["items"]:
            continue
        items[name] = price_item(qty, supplier_cfg["items"][name])
    return items
