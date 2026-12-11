"""FRIDAY's public demo: the five routes of the Project 7 contract, ready for strangers (friday-w26).

Run it on your computer:   uvicorn demo:app --port 8000
Then the local check:      python contract_check.py friday-w26 http://localhost:8000

The routes are written for you, in the order that keeps you safe: check the question, check the visitor's limit,
check the spend cap, and only then call the model. The parts that are easy to get subtly wrong are TODOs, here
(1 and 7), in guard.py (2 to 4) and in stats.py (5 and 6). Fill them in one at a time, and run `python -m pytest`
after each one: every red test names the TODO it is waiting for. Each TODO names the card that teaches it.

FRIDAY already a FastAPI app? Keep yours, and add these two lines to it (README.md, step 2):
    import demo
    demo.attach(app)
"""
import json
import os
import sys
import threading
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Body, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import model
import stats
from guard import SpendCap, Visitors
from store import Store

HERE = Path(__file__).parent

# ---------------------------------------------------------------- yours to change (README.md, Settings)
VERSION = "1.0.0"
NAME = "FRIDAY"
ONE_LINE = "Plans the weekly carpool for six friends, from seeded notes."   # the problem it solves, 140 characters at most
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://localhost:8000")     # your https:// address once it is deployed
REPO_URL = "https://github.com/your-name/your-demo-repo"               # this repo, public, on your own account
VIDEO_URL = "https://www.youtube.com/watch?v=your-video-id"            # the walkthrough: /tools/walkthrough-video.html
COST_SHEET_URL = REPO_URL + "/blob/main/COSTS.md"
CASE_STUDY_URL = REPO_URL + "/blob/main/CASE_STUDY.md"
DIAGRAM_URL = PUBLIC_URL + "/static/system.png"                        # served from docs/system.png, below

SPEND_CAP_USD = float(os.environ.get("SPEND_CAP_USD", "1.00"))   # the most this demo will ever spend; must be above 0
QUESTIONS_PER_HOUR = 2   # per visitor, 2 to 60. Keep it low: every extra one is another question in the crowd check
MAX_CHARS = 4000         # per question, 200 to 20000

# Every part of FRIDAY and how it is right now: "ok", "degraded" (on its plan B, still answering) or "parked"
# (off the stage). At least 5. Use your own parts and your keep / merge / park table (week 26, deck 1).
PARTS = {"server": "ok", "database": "ok", "model": "ok", "backup model": "ok", "evals": "ok", "voice": "parked"}

EVALS_FILE = HERE / "main-results.json"   # your week 10 eval run on main, committed after each merge
MODEL_SLOTS = int(os.environ.get("MODEL_SLOTS", "4"))   # model calls at once: fit it to your free tier
# ----------------------------------------------------------------

SORRY_CAP = "Sorry, FRIDAY has used up its budget for this demo. Please come back another day."
SORRY_DOWN = "Sorry, FRIDAY couldn't answer just now. Please try again in a minute."

NOW = time.time   # the tests swap this for a fake clock
STORE = Store(os.environ.get("DEMO_DB", str(HERE / "demo.db")))
VISITORS = Visitors(QUESTIONS_PER_HOUR)
SPEND = SpendCap(round(SPEND_CAP_USD * 1_000_000), STORE.spent_micro())
SLOTS = threading.Semaphore(MODEL_SLOTS)

router = APIRouter()


def log(*parts):
    print(*parts, file=sys.stderr, flush=True)


def check_question(question, visitor):
    """None when the request is fine, else (status, message) for a 400 or a 413. Runs before anything else, so a bad
    request is refused in a few milliseconds and never reaches the model."""
    if not isinstance(visitor, str) or not 1 <= len(visitor) <= 64:
        return 400, "visitor must be an id of 1 to 64 characters"
    # TODO 1 (deck s7-w26-d3, spot "cap-spot": the length check comes before the model, and
    #   reel "Before strangers arrive": so many words per question): return (400, "...") when question is not a
    #   str, or is empty or only spaces (question.strip() == ""). Return (413, "...") when len(question) is more
    #   than MAX_CHARS, with a message that says the limit. Otherwise return None.
    return None


def answer(question):
    """Deck s7-w26-d3, note "The crowd arrives all at once": calls wait their turn for a slot, and nothing waits
    past the deadline (8 s for a slot + 10 s for the call is under the 20 s each answer has)."""
    if not SLOTS.acquire(timeout=8):                                    # wait for a slot, 8 s at most
        return model.call_model(question, timeout=10, route="backup")   # week 21: the second route
    try:
        return model.call_model(question, timeout=10)                   # week 21: a time limit on every call
    finally:
        SLOTS.release()   # finally runs even when the call fails: always hand the slot back


@router.get("/health")
def health():
    """Within 2 s, and never a model call: it only says how each part is."""
    return {"ok": True, "version": VERSION, "parts": PARTS}


@router.get("/demo")
def demo():
    return {"name": NAME, "one_line": ONE_LINE, "diagram_url": DIAGRAM_URL, "cost_sheet_url": COST_SHEET_URL,
            "case_study_url": CASE_STUDY_URL, "video_url": VIDEO_URL, "repo_url": REPO_URL, "seeded": True,
            "spend_cap_usd": SPEND_CAP_USD, "limits": {"questions_per_hour": QUESTIONS_PER_HOUR, "max_chars": MAX_CHARS}}


@router.post("/demo/ask")
def ask(body: dict = Body(default={})):
    started = time.perf_counter()
    question, visitor = body.get("question"), body.get("visitor")
    problem = check_question(question, visitor)                        # 1. the question (TODO 1)
    if problem:
        status, message = problem
        return JSONResponse({"error": message}, status_code=status)
    wait = VISITORS.take(visitor, NOW())                               # 2. this visitor's limit (TODO 2)
    if wait > 0:
        return JSONResponse({"error": f"That's {QUESTIONS_PER_HOUR} questions this hour. Please try again in {wait} seconds.",
                             "retry_after_s": wait}, status_code=429, headers={"Retry-After": str(wait)})
    most = model.most_cost_micro(MAX_CHARS)
    if not SPEND.hold(most):                                           # 3. the spend cap, before the call (TODO 3)
        return JSONResponse({"error": SORRY_CAP}, status_code=503)
    trace_id = uuid.uuid4().hex
    reply, cost = None, 0
    try:
        reply = answer(question)                                       # 4. only now, the model
        cost = reply["cost_micro"]
    except Exception as e:   # a kind sorry, never a 500 (week 26, deck 1). A failed call is counted as costing 0:
        log(f"{trace_id}: {type(e).__name__}: {e}")   # if your provider bills timeouts, count `most` here instead.
    finally:
        SPEND.settle(most, cost)                                       # 5. give back the hold, pay the real cost (TODO 4)
    latency_ms = round((time.perf_counter() - started) * 1000)
    STORE.add(trace_id, NOW(), visitor, reply is not None, cost, latency_ms)
    if reply is None:
        return JSONResponse({"error": SORRY_DOWN, "trace_id": trace_id}, status_code=503)
    return {"answer": reply["answer"], "sources": reply["sources"], "trace_id": trace_id,
            "cost_usd": cost / 1_000_000, "latency_ms": latency_ms}


@router.get("/demo/stats")
def demo_stats():
    return stats.summary(STORE.since(NOW() - 7 * 86400), SPEND_CAP_USD)


def latest_evals(path):
    """GET /demo/evals from week 10's report: the file your eval workflow writes, committed on main."""
    with open(path, encoding="utf-8") as f:
        report = json.load(f)
    # TODO 7 (deck s3-w10-d5, spot "always-green": the report's "passed" and "cases", and note "ci-key": CI runs the
    #   eval; week 10's starter, friday/evals/run.py, writes the file with "commit" and "finished_at" too): return
    #   {"commit": report["commit"], "ran_at": report["finished_at"],
    #    "suites": [{"name": "friday", "n": report["cases"], "passed": report["passed"]}]}
    #   One suite per eval file you run: add more if you have them. The checker wants one with n of 50 or more,
    #   a run from the last 14 days, and a commit that is in this repo.
    raise NotImplementedError("TODO 7 in demo.py: latest_evals() should turn week 10's report into the contract's shape")


@router.get("/demo/evals")
def demo_evals():
    if not EVALS_FILE.exists():
        return JSONResponse({"error": f"no eval run yet: commit your week 10 run on main as {EVALS_FILE.name}"}, status_code=404)
    return latest_evals(EVALS_FILE)


def attach(app):
    """Adds the five routes to app, serves docs/ at /static (so /static/system.png is your diagram), and makes
    sure a bad request gets a 400 and anything unexpected a polite 503: never a 500."""
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=HERE / "docs"), name="static")

    @app.exception_handler(RequestValidationError)
    async def bad_request(request, exc):
        return JSONResponse({"error": 'send JSON like {"question": "...", "visitor": "..."}'}, status_code=400)

    @app.exception_handler(Exception)
    async def never_a_500(request, exc):
        log(f"{request.method} {request.url.path}: {type(exc).__name__}: {exc}")
        return JSONResponse({"error": SORRY_DOWN}, status_code=503)


app = FastAPI(title=NAME)
attach(app)
