"""Shared test kit: a fake model and the demo on a fresh database. Nothing here touches the network or the real
clock, so the tests run the same way every time, with the network switched off (the tests workflow does that)."""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so `import demo` finds the files next to tests/
os.environ["DEMO_DB"] = str(Path(tempfile.mkdtemp()) / "demo.db")  # never the real log

import demo  # noqa: E402
import model  # noqa: E402
from guard import SpendCap, Visitors  # noqa: E402
from store import Store  # noqa: E402


class FakeModel:
    """Stands in for model.call_model, and counts how often it was called (so it is also a mock).
    cost: micro-dollars per answer. delay: seconds each answer takes. fail: raise instead of answering."""

    def __init__(self, cost=0, delay=0.0, fail=False):
        self.cost, self.delay, self.fail = cost, delay, fail
        self.calls = 0
        self.lock = threading.Lock()

    def __call__(self, question, timeout=10, route="main"):
        with self.lock:
            self.calls += 1
        if self.delay:
            time.sleep(self.delay)
        if self.fail:
            raise model.ModelDown("the fake model is down")
        return {"answer": "From the seeded notes: Noor drives on Monday.",
                "sources": [{"title": "FRIDAY's seeded demo notes", "url": None}], "cost_micro": self.cost}


class Clock:
    """A fake clock: set .now to any time, in seconds."""

    def __init__(self, now=1_800_000_000.0):
        self.now = now

    def __call__(self):
        return self.now


@pytest.fixture
def fake(monkeypatch):
    f = FakeModel()
    monkeypatch.setattr(model, "call_model", f)
    return f


@pytest.fixture
def most(monkeypatch):
    """Fixes the most a call can cost at 1,000 micro-dollars ($0.001), whatever routes are set up."""
    monkeypatch.setattr(model, "most_cost_micro", lambda max_chars: 1000)
    return 1000


@pytest.fixture
def client(tmp_path, monkeypatch, fake, most):
    """The real app on a fresh database, the fake model, a fake clock, and a $1 cap."""
    from fastapi.testclient import TestClient
    clock = Clock()
    monkeypatch.setattr(demo, "NOW", clock)
    monkeypatch.setattr(demo, "STORE", Store(str(tmp_path / "demo.db")))
    monkeypatch.setattr(demo, "VISITORS", Visitors(demo.QUESTIONS_PER_HOUR))
    monkeypatch.setattr(demo, "SPEND", SpendCap(1_000_000))
    monkeypatch.setattr(demo, "EVALS_FILE", tmp_path / "main-results.json")
    c = TestClient(demo.app, raise_server_exceptions=False)   # a crash must come back as a reply, never as a 500
    c.clock, c.fake = clock, fake
    return c


def ask(client, question="Who drives on Monday?", visitor="v1"):
    return client.post("/demo/ask", json={"question": question, "visitor": visitor})
