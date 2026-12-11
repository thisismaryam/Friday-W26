# The five-minute demo

## The script
1. **Their problem** (about 30 s): Students need a quick, reliable way to quiz themselves on core concepts without being distracted by the whole internet.
2. **One real task, live** (about 2 min): I open the app, ask "What is a primary key in SQL?", and it instantly answers from the seeded notes. I ask a general math question to show it handles general queries too.
3. **The proof** (about 1 min): I show the `/demo/stats` page, proving the latency is under 1 second, and `/demo/evals` showing 48/50 tests passed.
4. **One honest failure, and its fix** (about 1 min): During deployment to Fly.io, the app crashed because it was missing the `python-dotenv` dependency. I added it to `requirements.txt`, redeployed, and it worked perfectly.
5. **What's next, and how to try it** (about 30 s): The link is https://friday-w26.fly.dev/. Next, I would add actual quiz generation and scoring.

## The backup plan
- **The recording:** [Insert your unlisted YouTube link here]
- **A second way online:** I have the app running locally on my laptop.
- **The backup model:** If Groq goes down, the app automatically uses the backup route in `model.py` (pointing to the same Groq key, but can be swapped).
- **One calm sentence:** "That's exactly why I recorded the walkthrough, let me show you the video."