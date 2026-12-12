"""Follow-Up Reminder Board — a tiny Flask app for operations follow-ups.

Keeps a list of people / accounts to follow up with, the next follow-up date,
and the status of each one. Overdue items are highlighted on the board, and
the list can be exported as CSV for a weekly report.

Storage is a plain JSON file (data/followups.json) so the whole app stays
dependency-light and easy to run locally. No database, no accounts.
"""

import csv
import io
import json
import os
from datetime import date, timedelta

from flask import Flask, abort, redirect, render_template, request, Response, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "followups.json")
SEED_FILE = os.path.join(BASE_DIR, "data", "sample_followups.json")

app = Flask(__name__)

STATUSES = ["waiting", "replied", "done"]


# The sample rows are anchored to this date (one due that day); on first
# run they are shifted so the same overdue/due-today/upcoming mix shows
# whatever day the board is first opened, instead of all reading overdue.
SEED_ANCHOR = date(2026, 11, 5)


def _normalise(items, source):
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise ValueError(f"{source} must contain a JSON list of objects")
    for item in items:
        for field in ("contact", "company", "topic", "next_followup", "status"):
            item.setdefault(field, "")
        item.setdefault("id", 0)
    return items


def load_followups(today=None):
    """Load follow-ups from the JSON store; fall back to shifted sample data."""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            try:
                return _normalise(json.load(f), DATA_FILE)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{DATA_FILE} is not valid JSON: {exc}") from None
    with open(SEED_FILE, encoding="utf-8") as f:
        items = _normalise(json.load(f), SEED_FILE)
    shift = (today or date.today()) - SEED_ANCHOR
    for item in items:
        try:
            due = date.fromisoformat(item.get("next_followup") or "") + shift
            item["next_followup"] = due.isoformat()
        except (ValueError, TypeError):
            pass
    return items


def save_followups(items):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def classify(item, today=None):
    """Return 'overdue', 'due-today', 'upcoming' or 'closed' for one item."""
    today = today or date.today()
    if item.get("status") in ("replied", "done"):
        return "closed"
    try:
        due = date.fromisoformat(item.get("next_followup") or "")
    except (ValueError, TypeError):
        # A stored date that cannot be parsed needs attention, not a 500.
        return "overdue"
    if due < today:
        return "overdue"
    if due == today:
        return "due-today"
    return "upcoming"


def summary(items, today=None):
    """Counts per bucket, for the header stats on the board."""
    counts = {"overdue": 0, "due-today": 0, "upcoming": 0, "closed": 0}
    for item in items:
        counts[classify(item, today)] += 1
    return counts


def _load_or_500():
    try:
        return load_followups()
    except (OSError, ValueError) as exc:
        abort(500, f"Could not load follow-ups: {exc}")


@app.route("/")
def board():
    items = _load_or_500()
    today = date.today()
    decorated = sorted(
        ((item, classify(item, today)) for item in items),
        key=lambda pair: (pair[1] != "overdue", str(pair[0].get("next_followup") or "")),
    )
    return render_template(
        "board.html",
        items=decorated,
        counts=summary(items, today),
        today=today.isoformat(),
        statuses=STATUSES,
    )


@app.route("/add", methods=["POST"])
def add():
    contact = request.form.get("contact", "").strip()
    topic = request.form.get("topic", "").strip()
    next_followup = request.form.get("next_followup", "").strip()
    if not contact or not topic or not next_followup:
        abort(400, "Contact, topic and next follow-up date are all required.")
    try:
        date.fromisoformat(next_followup)
    except ValueError:
        abort(400, "Next follow-up date must be a real date (YYYY-MM-DD).")
    items = _load_or_500()
    new_id = max((i["id"] for i in items if isinstance(i.get("id"), int)), default=0) + 1
    items.append(
        {
            "id": new_id,
            "contact": contact,
            "company": request.form.get("company", "").strip(),
            "topic": topic,
            "next_followup": next_followup,
            "status": "waiting",
        }
    )
    save_followups(items)
    return redirect(url_for("board"))


@app.route("/status/<int:item_id>/<status>", methods=["POST"])
def set_status(item_id, status):
    if status not in STATUSES:
        abort(400, "Unknown status.")
    items = _load_or_500()
    for item in items:
        if item.get("id") == item_id:
            item["status"] = status
            break
    else:
        abort(404, "Follow-up not found.")
    save_followups(items)
    return redirect(url_for("board"))


@app.route("/export.csv")
def export_csv():
    items = _load_or_500()
    today = date.today()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "contact", "company", "topic", "next_followup", "status", "bucket"])
    for item in sorted(items, key=lambda i: str(i.get("next_followup") or "")):
        writer.writerow(
            [
                item.get("id", ""),
                item.get("contact", ""),
                item.get("company", ""),
                item.get("topic", ""),
                item.get("next_followup", ""),
                item.get("status", ""),
                classify(item, today),
            ]
        )
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=followups.csv"},
    )


if __name__ == "__main__":
    app.run(debug=False)
