"""GET /demo/stats, worked out from the log rows of the last 7 days, so the numbers always add up.

Fill in the TODOs, one at a time, and run the tests after each one: a red test names the TODO it is waiting for.
"""
import math


def percentile(values, share):
    """The nearest-rank percentile of a list of whole milliseconds: share 0.95 gives p95. 0 for an empty list."""
    if not values:
        return 0
    ordered = sorted(values)
    n = len(ordered)
    idx = math.ceil(share * n) - 1
    return ordered[idx]


def cost_per_success(spend_usd, succeeded):
    """Everything spent, divided by the answers that worked. None when nothing has worked yet."""
    # TODO 6 FIXED:
    if succeeded == 0:
        return None
    return spend_usd / succeeded


def summary(rows, cap_usd):
    """rows: one dict per question that reached the model, like
    {"visitor": "v1", "ok": True, "cost_micro": 120, "latency_ms": 840}. cost_micro is in millionths of a dollar."""
    spend_usd = sum(r["cost_micro"] for r in rows) / 1_000_000
    succeeded = sum(1 for r in rows if r["ok"])
    times = [r["latency_ms"] for r in rows]
    return {
        "window": "7d",
        "visitors": len({r["visitor"] for r in rows}),
        "questions": len(rows),
        "succeeded": succeeded,
        "spend_usd": spend_usd,
        "cost_per_success_usd": cost_per_success(spend_usd, succeeded),
        "p50_ms": percentile(times, 0.50),
        "p95_ms": percentile(times, 0.95),
        "spend_cap_usd": cap_usd,
    }
