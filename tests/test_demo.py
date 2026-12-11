"""The Project 7 contract, run against the demo on your computer with a fake model: no network, no key, no real clock.

    python -m pytest

They fail until you fill in the TODOs, and each message names the TODO to look at. Keep them green when you change
the demo, and add a test of your own for every limit you change. The real check (and contract_check.py) asks the
same questions of your live app.
"""
import json
import math
import sys
import threading
import time

import demo
import guard
import stats
from conftest import FakeModel, ask


def at_once(n, fn):
    """Runs fn(i) for i in range(n) in n threads that all start together, like the crowd. Returns the results."""
    out = [None] * n
    gate = threading.Barrier(n)

    def run(i):
        gate.wait()
        out[i] = fn(i)

    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)   # switch threads as often as possible, so a missing lock shows up
    try:
        threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(old)
    return out


class CountingLock:
    """A real lock that also counts how often it was taken, to show the guards use it."""

    def __init__(self):
        self.inner = threading.Lock()
        self.taken = 0

    def __enter__(self):
        self.inner.acquire()
        self.taken += 1
        return self

    def __exit__(self, *exc):
        self.inner.release()


def status(reply):
    """demo.ask returns a dict (200) or a JSONResponse with its own status."""
    return getattr(reply, "status_code", 200)


def test_health_is_quick_with_five_parts_and_no_model_call(client):
    started = time.perf_counter()
    r = client.get("/health")
    took = time.perf_counter() - started
    body = r.json()
    assert r.status_code == 200 and body["ok"] is True and body["version"], f"GET /health: 200 with ok and a version, got {r.status_code} {body}"
    assert len(body["parts"]) >= 5 and set(body["parts"].values()) <= {"ok", "degraded", "parked"}, f"PARTS in demo.py: at least 5, each ok, degraded or parked; got {body['parts']}"
    assert took < 2 and client.fake.calls == 0, "GET /health answers within 2 s and never calls the model"


def test_the_demo_manifest_has_every_field_the_contract_names(client):
    d = client.get("/demo").json()
    for key in ("name", "one_line", "diagram_url", "cost_sheet_url", "case_study_url", "video_url", "repo_url"):
        assert isinstance(d.get(key), str) and d[key], f"GET /demo needs {key}"
    assert len(d["one_line"]) <= 140, "ONE_LINE in demo.py: 140 characters at most"
    assert d["seeded"] is True and d["spend_cap_usd"] > 0, "seeded is true, and the spend cap is above 0"
    assert 2 <= d["limits"]["questions_per_hour"] <= 60 and 200 <= d["limits"]["max_chars"] <= 20000, f"the limits must be in the contract's range, got {d['limits']}"


def test_a_good_question_gets_the_contract_shape(client):
    a, b = ask(client), ask(client, visitor="v2")
    assert a.status_code == 200 and b.status_code == 200, f"a normal question gets 200, got {a.status_code} {a.text}"
    body = a.json()
    for key, kind in (("answer", str), ("sources", list), ("trace_id", str), ("cost_usd", (int, float)), ("latency_ms", int)):
        assert isinstance(body.get(key), kind), f"POST /demo/ask: {key} should be {kind}, got {body.get(key)!r}"
    assert a.json()["trace_id"] != b.json()["trace_id"], "every answer gets its own trace_id"


def test_an_empty_question_gets_400_before_the_model(client):
    for question in ("", "   ", None, 42):
        r = client.post("/demo/ask", json={"question": question, "visitor": "v1"})
        assert r.status_code == 400 and r.json().get("error"), f"TODO 1 in demo.py: question {question!r} gets 400 with an error, got {r.status_code} {r.text}"
    assert client.fake.calls == 0, "TODO 1 in demo.py: a refused question never reaches the model"


def test_one_character_too_long_gets_413_before_the_model(client):
    started = time.perf_counter()
    r = ask(client, "x" * (demo.MAX_CHARS + 1))
    assert r.status_code == 413 and r.json().get("error"), f"TODO 1 in demo.py: MAX_CHARS + 1 characters gets 413 with an error, got {r.status_code} {r.text}"
    assert time.perf_counter() - started < 2 and client.fake.calls == 0, "TODO 1: refused within 2 s, before the model"
    assert ask(client, "x" * demo.MAX_CHARS).status_code == 200, "TODO 1: exactly MAX_CHARS characters is still fine"


def test_a_visitor_over_the_hourly_limit_gets_429_and_another_still_gets_200(client):
    limit = demo.QUESTIONS_PER_HOUR
    got = [ask(client, visitor="busy").status_code for _ in range(limit)]
    assert got == [200] * limit, f"the first {limit} questions an hour get 200, got {got}"
    r = ask(client, visitor="busy")
    assert r.status_code == 429, f"TODO 2 in guard.py: question {limit + 1} in an hour gets 429, got {r.status_code}"
    wait = r.json().get("retry_after_s")
    assert isinstance(wait, int) and wait > 0, f"TODO 2: a 429 says how long to wait, in whole seconds above 0, got {wait!r}"
    assert ask(client, visitor="someone-else").status_code == 200, "TODO 2: the limit is per visitor, so another visitor still gets in"


def test_retry_after_counts_down_to_when_the_oldest_question_leaves_the_hour(client):
    v = guard.Visitors(2)
    assert v.take("a", 1000) == 0 and v.take("a", 1600) == 0, "TODO 2 in guard.py: the first 2 questions get in (0)"
    got = v.take("a", 2000)
    assert got == 1000 + 3600 - 2000, f"TODO 2: the oldest question (at 1000) leaves the hour at 4600, so wait 2600 s, got {got}"
    assert v.take("a", 4601) == 0, "TODO 2: once the oldest question is over an hour old, the visitor gets in again"


def test_twenty_at_once_from_one_visitor_let_exactly_the_limit_through(client):
    v = guard.Visitors(5)
    v.lock = CountingLock()
    got = at_once(40, lambda i: v.take("crowd", 1000.0))
    allowed = got.count(0)
    assert allowed == 5, f"TODO 2 in guard.py: 40 questions at once from one visitor with a limit of 5 let {allowed} through. Check and count inside `with self.lock:`"
    assert v.lock.taken >= 40, f"TODO 2 in guard.py: take() must check and count inside `with self.lock:`, every time; the lock was taken {v.lock.taken} times for 40 questions"


def test_the_cap_is_checked_before_the_model_is_called(client, monkeypatch):
    monkeypatch.setattr(demo, "SPEND", guard.SpendCap(1_000_000, spent_micro=1_000_000))   # the cap is used up
    r = ask(client)
    assert r.status_code == 503 and "budget" in r.json().get("error", ""), f"TODO 3 in guard.py: at the cap, a polite 503 that mentions the budget, got {r.status_code} {r.text}"
    assert client.fake.calls == 0, "TODO 3: at the cap, the model is never called: check first, then spend"


def test_many_at_once_never_spend_past_the_cap(client, monkeypatch, most):
    slow = FakeModel(cost=most, delay=0.05)          # every answer costs the most a call can cost
    monkeypatch.setattr(demo.model, "call_model", slow)
    monkeypatch.setattr(demo, "SPEND", guard.SpendCap(3 * most))   # room for exactly 3 answers
    demo.SPEND.lock = CountingLock()
    monkeypatch.setattr(demo, "SLOTS", threading.Semaphore(20))
    got = at_once(20, lambda i: demo.ask({"question": "Who drives on Friday?", "visitor": f"v{i}"}))
    codes = sorted(status(r) for r in got)
    assert codes.count(200) == 3, f"TODO 3 in guard.py: a cap with room for 3 answers lets 3 through, even when 20 arrive at once; got {codes.count(200)}"
    assert demo.SPEND.spent <= 3 * most, f"TODO 3 and 4: spending passed the cap: {demo.SPEND.spent} of {3 * most}"
    assert demo.SPEND.lock.taken >= 20 + 3, f"TODO 3 and 4 in guard.py: hold() and settle() work inside `with self.lock:`; the lock was taken {demo.SPEND.lock.taken} times"


def test_settle_pays_the_real_cost_and_gives_the_hold_back(client, monkeypatch, most):
    monkeypatch.setattr(demo.model, "call_model", FakeModel(cost=250))
    for i in range(3):
        assert ask(client, visitor=f"v{i}").status_code == 200
    assert demo.SPEND.spent == 750 and demo.SPEND.held == 0, f"TODO 4 in guard.py: 3 answers at 250 micro-dollars: spent 750, nothing left held; got spent {demo.SPEND.spent}, held {demo.SPEND.held}"


def test_percentiles_use_the_nearest_rank():
    times = list(range(100, 0, -1))   # 100 times, slowest first: percentile must sort them
    assert stats.percentile(times, 0.95) == 95 and stats.percentile(times, 0.50) == 50, f"TODO 5 in stats.py: for 1 to 100, p95 is 95 and p50 is 50; got {stats.percentile(times, 0.95)} and {stats.percentile(times, 0.50)}"
    assert stats.percentile([7], 0.95) == 7, "TODO 5: one time is its own p95"
    assert stats.percentile([], 0.95) == 0, "TODO 5: no times yet gives 0"


def test_cost_per_success_is_everything_spent_over_the_answers_that_worked():
    got = stats.cost_per_success(0.30, 3)
    assert got is not None and math.isclose(got, 0.1), f"TODO 6 in stats.py: $0.30 over 3 good answers is $0.10, got {got}"
    assert stats.cost_per_success(0.0, 0) is None, "TODO 6: with no good answers it is None (null in the JSON)"


def test_stats_add_up_after_real_questions(client, monkeypatch):
    monkeypatch.setattr(demo.model, "call_model", FakeModel(cost=400))
    for i in range(4):
        assert ask(client, visitor=f"v{i % 2}").status_code == 200
    monkeypatch.setattr(demo.model, "call_model", FakeModel(fail=True))
    assert ask(client, visitor="v9").status_code == 503, "a broken model gets a polite 503"
    s = client.get("/demo/stats").json()
    assert s["window"] == "7d" and s["questions"] == 5 and s["succeeded"] == 4 and s["visitors"] == 3, f"5 questions from 3 visitors, 4 answered; got {s}"
    assert abs(s["spend_usd"] - 0.0016) < 1e-12 and s["spend_usd"] <= s["spend_cap_usd"], f"4 answers at $0.0004: $0.0016, under the cap; got {s}"
    assert s["cost_per_success_usd"] is not None and abs(s["cost_per_success_usd"] - 0.0004) < 1e-9, f"TODO 6 in stats.py: $0.0016 over 4 answers is $0.0004, got {s['cost_per_success_usd']}"
    assert isinstance(s["p50_ms"], int) and isinstance(s["p95_ms"], int) and s["p50_ms"] <= s["p95_ms"], f"TODO 5 in stats.py: p50 and p95 are whole ms, p50 never above p95; got {s}"


def test_a_broken_model_gets_a_polite_503_never_a_500(client, monkeypatch):
    monkeypatch.setattr(demo.model, "call_model", FakeModel(fail=True))
    r = ask(client)
    assert r.status_code == 503 and r.json().get("error"), f"a model that fails gets a kind sorry (503), never a 500; got {r.status_code} {r.text}"
    r = client.post("/demo/ask", content="this is not JSON", headers={"content-type": "application/json"})
    assert r.status_code == 400 and r.json().get("error"), f"a request that isn't JSON gets 400, got {r.status_code} {r.text}"


def test_evals_report_the_latest_week_10_run(client):
    assert client.get("/demo/evals").status_code == 404, "no main-results.json yet: 404 with an error, never a 500"
    report = {"commit": "a" * 40, "finished_at": "2026-11-20T09:00:00+00:00", "cases": 50, "passed": 46, "results": []}
    demo.EVALS_FILE.write_text(json.dumps(report), encoding="utf-8")
    r = client.get("/demo/evals")
    assert r.status_code == 200, f"TODO 7 in demo.py: GET /demo/evals serves week 10's report, got {r.status_code} {r.text}"
    body = r.json()
    assert body == {"commit": "a" * 40, "ran_at": "2026-11-20T09:00:00+00:00", "suites": [{"name": "friday", "n": 50, "passed": 46}]}, f"TODO 7: commit, ran_at and one suite with n and passed; got {body}"
