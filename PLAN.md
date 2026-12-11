# PLAN

## Week 26

**The demo question:** Can a student understand a complex SQL or Algebra concept and test their understanding?

**Who will be in the audience:** Computer Science students and self-taught developers.

**A good answer looks like:** The visitor asks a question about a seeded topic, gets a clear explanation, and the answer is returned in under 1 second.

### Design review

| Part | Why it's here | What happens when it dies | What it costs each month | Keep, merge or park |
|---|---|---|---|---|
| Server (Fly.io) | Hosts the FastAPI app. | The whole app goes down. Plan B: Redeploy locally. | $0 (Free tier) | Keep |
| Database (SQLite) | Logs trace IDs and spend cap. | Spend cap resets, stats fail. Plan B: Wipe and restart. | $0 (Included) | Keep |
| Model (Groq) | Generates the exam answers. | The app returns 503. Plan B: Switch to backup model route. | $0 (Free tier) | Keep |
| Evals | Proves the app works. | `/demo/evals` returns 404. | $0 | Keep |
| Voice | Text-to-speech for questions. | Nothing, it's not built yet. | $0 | Park |

**Single point of failure and its plan B:** The Fly.io hosting. If the Fly machine crashes or runs out of credits, the app goes offline. Plan B is to run it locally and use a tunneling service (like ngrok) or deploy to Render.

**Feature freeze from:** December 15, 2026.