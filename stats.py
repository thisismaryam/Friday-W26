"""GET /demo/stats, worked out from the log rows of the last 7 days, so the numbers always add up.

Fill in the TODOs, one at a time, and run the tests after each one: a red test names the TODO it is waiting for.
"""
import math


def percentile(values, share):
    """The nearest-rank percentile of a list of whole milliseconds: share 0.95 gives p95. 0 for an empty list."""
    # TODO 5 (deck s7-w24-d1, fill "p95-fill"): return 0 when values is empty. Otherwise sort the values,
    #   fastest first, and return the one at place math.ceil(share * n) - 1, where n is how many there are.
    #   For 100 values that is place 49 for p50 and place 94 for p95. Sorting first is why p50 is never above p95.
    return 0


def cost_per_success(spend_usd, succeeded):
    """Everything spent, divided by the answers that worked. None when nothing has worked yet."""
    # TODO 6 (deck s7-w26-d3, fill "per-success-fill"): return None when succeeded is 0 (the contract's null:
    #   never divide by zero). Otherwise return spend_usd / succeeded.
    return 0.0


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
