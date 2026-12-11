# What FRIDAY costs

| Part | Fixed or per answer | Price | Each month | Where the price comes from |
|---|---|---|---|---|
| Fly.io Host | Fixed | $0 | $0 | Fly.io Free allowance (checked Dec 11, 2026) |
| Groq API | Per answer | $0 | $0 | Groq Free tier for openai/gpt-oss-20b (checked Dec 11, 2026) |
| Coding Agent | Fixed | $0 | $0 | N/A |

**The month's total:** $0.00

**Cost per successful answer:** $0.00 (Because we are on free tiers, and `model.py` uses `(0, 0)` pricing).

**The spend cap:** `SPEND_CAP_USD` in `demo.py` is set to $1.00. When reached, FRIDAY returns: "Sorry, FRIDAY has used up its budget for this demo. Please come back another day."

**Limits per visitor:** 2 questions an hour, 4000 characters per question.

**With 10 times the visitors:** The cost remains $0, but we would hit Groq's rate limit. We would need to add a paid API key, which would cost roughly $0.15 per 1 million tokens.