# Follow-Up Reminder Board

A tiny Flask web app for keeping track of who to follow up with and when —
the kind of board an operations executive checks every morning so no reply,
application, or recruiter thread slips through the cracks.

## What it does

- Lists follow-ups (contact, company, topic, next follow-up date, status).
- Buckets each item automatically: **overdue**, **due today**, **upcoming**, or **closed** (replied / done), with a count for each at the top of the board.
- Overdue rows are highlighted red, due-today rows amber.
- Add a new follow-up from the form on the board; change any item's status
  (waiting / replied / done) with one click.
- **Export CSV** downloads the whole list with its bucket, ready for a weekly
  status report.

Storage is a plain JSON file (`data/followups.json`), created from the sample
data on first run — no database or account setup needed.

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Then open http://127.0.0.1:5000/ in a browser.

## Sample data

`data/sample_followups.json` ships with 6 fictional follow-ups (made-up
contacts and companies), so the board is useful the moment it starts.
Their dates are anchored to 2026-11-05 in the file and shifted relative
to today on first run, so the overdue / due-today / upcoming mix below
shows on any day instead of everything reading overdue.
Your real follow-up list lives in `data/followups.json`, which is git-ignored
and never uploaded.

## Sample output

Board header counts (sample seed, any day; dates shown are the
2026-11-05 anchor example):

```
Overdue: 1 | Due today: 1 | Upcoming: 3 | Closed: 1
```

CSV export (`/export.csv`):

```
id,contact,company,topic,next_followup,status,bucket
5,David Chen,HealthBridge,"Operations Lead — interview form, page 4 needs video link",2026-11-04,waiting,overdue
3,Sara Iqbal,TalentHub,"Talent & Operations intro message sent, seen",2026-11-05,waiting,due-today
```

## Tests

```bash
.venv/bin/python -m pytest -q
```

Checks that the board loads with the relative sample mix, adding and
marking done works, the CSV export is correct, bad input is rejected
with 400/404, classify boundaries (closed / due-today / upcoming) hold,
and a malformed JSON store gives a clear 500 message. Tests use a
temporary data file and never touch your real list.

## Files

- `app.py` — the Flask app (routes, bucket logic, CSV export)
- `templates/board.html` — the board page
- `static/style.css` — board styling
- `data/sample_followups.json` — sample follow-up data
- `test_app.py` — smoke tests using Flask's test client
- `requirements.txt` — Flask, plus pytest for the tests (pinned)

## License

MIT — see [LICENSE](LICENSE).
