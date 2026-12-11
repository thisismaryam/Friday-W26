# FRIDAY, week 26: the public demo (Project 7 starter)

This starter holds the part of Project 7 that is easiest to get subtly wrong: the five routes of the contract,
with their exact JSON, their time limits, a spend cap checked before every model call, a limit per visitor, stats
that add up, and never a 500, even when twenty strangers arrive at once. Plus outlines for the write-ups.

| File | What it is |
|---|---|
| `demo.py` | The five routes: `/health`, `/demo`, `/demo/ask`, `/demo/stats`, `/demo/evals`. Your settings at the top. TODOs 1 and 7. |
| `guard.py` | The limit per visitor and the spend cap, safe under a crowd. TODOs 2 to 4. |
| `stats.py` | `GET /demo/stats` from the log: p50, p95, the cost per success. TODOs 5 and 6. |
| `store.py` | The log: one row per question in SQLite, numbers only. |
| `model.py` | Where FRIDAY plugs in: the model call, its price, Season 5's shield, the backup route. |
| `seed/notes.md` | The seeded demo data: made up, the same every time. |
| `tests/test_demo.py` | Ready tests with a fake model. Red until the TODOs are done; each message names its TODO. |
| `PLAN.md`, `COSTS.md`, `DEMO.md`, `QUESTIONS.md`, `CASE_STUDY.md` | Outlines for the write-ups the project page asks for. |
| `docs/` | Your two drawings go here; the app serves this folder at `/static`. |
| `converge.json` | `demo_url`: change it to your HTTPS address. |
| `.github/workflows/tests.yml` | The tests workflow, the same as in your earlier FRIDAY repos. |

Each TODO names the card that teaches it.

## 1. Put it in this project's repo

Copy the files **inside** the `friday-w26` folder to the top of this project's new repo, next to the FRIDAY code
you bring from your earlier repos. Don't keep them in a `friday-w26/` subfolder: `import demo` and the tests expect
them at the top. If the repo already has a `requirements.txt`, `.gitignore`, `PLAN.md` or `tests.yml`, keep yours:
add the four lines of this `requirements.txt` to yours, and add this `PLAN.md`'s Week 26 section to yours.

## 2. Run the tests

You need Python 3.12 or newer. In a terminal, at the top of the repo:

```
python -m pip install -r requirements.txt
python -m pytest
```

On a Mac or Linux, type `python3` if `python` is not found. Fill the TODOs in order, and run the tests after each one.

**FRIDAY already has a FastAPI app?** Keep it, and add the demo to it instead of running `demo:app`:

```python
import demo
demo.attach(app)
```

Put those lines **before** any `app.mount("/", ...)` line (week 8's web page): a mount at `/` answers everything
that comes after it.

## 3. Run it on your computer

Set your model's three settings (week 8), then start it:

```
export MODEL_BASE_URL=https://your-provider.example/v1
export MODEL_API_KEY=your-key
export FRIDAY_MODEL=your-model-name
uvicorn demo:app --port 8000
```

On Windows PowerShell: `$env:MODEL_BASE_URL = "https://your-provider.example/v1"`, and the same for the others.
Then, in a second terminal, run [the local contract check](https://learn.crovenai.com/tools/contract_check.py):
`python contract_check.py friday-w26 http://localhost:8000`. It uses sample inputs, so passing it does not
guarantee the real check, and the published links only pass once they are real HTTPS addresses.

## Settings

| Setting | Where | What it is |
|---|---|---|
| `NAME`, `ONE_LINE`, `REPO_URL`, `VIDEO_URL`, `PARTS` | top of `demo.py` | Your demo: change every one. |
| `QUESTIONS_PER_HOUR`, `MAX_CHARS` | top of `demo.py` | The limits per visitor. Keep the hourly one low (below). |
| `MODEL_BASE_URL`, `MODEL_API_KEY`, `FRIDAY_MODEL` | host settings | The model, as in week 8. Never in the code. |
| `BACKUP_BASE_URL`, `BACKUP_API_KEY`, `BACKUP_MODEL` | host settings | The second route (week 21), used when every slot is busy. Optional. |
| `PRICES` | `model.py` | Your model's price per million tokens, from your provider's page. A free tier is `(0, 0)`. |
| `PUBLIC_URL` | host settings | Your app's own `https://` address: the diagram is served from it. |
| `SPEND_CAP_USD` | host settings | The most this demo will ever spend, in dollars. Above 0. Default 1. |
| `MODEL_SLOTS` | host settings | How many model calls run at once. Default 4: fit it to your free tier. |
| `DEMO_DB` | host settings | Where the SQLite log lives. Default `demo.db` next to `demo.py`. |

The spend cap starts from the log's total when the app starts, so a restart can't reset it. That only works if
the log survives: some free hosts wipe their disk on every restart. Check your host's docs for a disk that
survives (a volume), and point `DEMO_DB` at it.

## The crowd

The final boss sends 20 questions at once from 10 visitors, then one with a pasted document, then
`questions_per_hour` questions at once from one visitor, then two more. Each answer has 20 seconds. On a free tier that is hard. What helps, all free: keep `QUESTIONS_PER_HOUR` at 2, the lowest the check
accepts; let calls wait for a slot (`MODEL_SLOTS`, week 26, deck 3); and set up the backup route. Count your calls
first: [the crowd on a free tier](https://learn.crovenai.com/free-options#the-crowd). We have not run this check against every free route,
so run yours early.

## What is still yours to build

- `main-results.json`: your week 10 eval suite, run on main in CI and committed after each merge. `GET /demo/evals`
  serves it (TODO 7).
- FRIDAY itself in `model.py`: your notes search, your router, your seeded data.
- `docs/context.png` and `docs/system.png`, linked from your README.
- The write-ups: `PLAN.md`'s Week 26 section, `COSTS.md`, `DEMO.md`, `QUESTIONS.md`, `CASE_STUDY.md`.
- The recorded walkthrough: [the walkthrough guide](https://learn.crovenai.com/tools/walkthrough-video.html).
- The live demo, to at least five people you don't know.
