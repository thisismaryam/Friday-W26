# Drawings

Put your two drawings here (week 26, deck 2, and the project page, m2):

- `context.png` (or `.svg`): FRIDAY as one box, the people who use it and the outside services it calls.
- `system.png` (or `.svg`): the kept parts inside, every arrow labelled, the dashed trust line, and the demo
  question's request path marked.

`demo.py` serves this folder at `/static`, so `/static/system.png` is the `diagram_url` in `GET /demo`. If you draw
it as `.svg`, change `DIAGRAM_URL` in `demo.py` to end in `system.svg`. Check it before you submit (keep the quotes):

    curl -I "https://your-app.example.com/static/system.png"

It must say `200` and `content-type: image/png` (or `image/svg+xml`).
