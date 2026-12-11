# Case study

## 1. Problem
Students need a safe, fast, and strictly scoped AI tutor that answers questions from a verified syllabus.

## 2. Build
FRIDAY is a FastAPI application deployed on Fly.io. When a user asks a question, it goes through a visitor limit check, a spend cap check, and then hits the Groq LLM API. The request path is highlighted in `docs/system.png`.

## 3. Proof
In our latest CI evaluation (commit `443e84b`), FRIDAY passed 48 out of 50 test cases (96%). This includes tests for SQL knowledge, general math, and prompt injection resistance. Link to [eval run](https://github.com/thisismaryam/Friday-W26/blob/main/main-results.json).

## 4. Cost
The cost per success is $0.00. See [COSTS.md](https://github.com/thisismaryam/Friday-W26/blob/main/COSTS.md) for the full breakdown.

## 5. Three real failures
1. **The Groq 403 Forbidden:** `urllib` was blocked by Cloudflare. I added a custom `User-Agent` header to `model.py`, and the error disappeared.
2. **The Fly.io crash loop:** The app restarted 10 times because `python-dotenv` was missing. I added it to `requirements.txt`, and the app started in 1 second.
3. **The Enter key didn't work:** The frontend required a mouse click. I added an `onkeydown` listener in `index.html`, improving accessibility immediately.