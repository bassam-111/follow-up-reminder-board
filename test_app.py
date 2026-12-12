"""Smoke tests for the Follow-Up Reminder Board (Flask test client).

Run with: python -m pytest -q   (or: python test_app.py)
Tests use a temporary data file, never the real data/followups.json.
"""
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as board  # noqa: E402


def _client(tmp_path, monkeypatch):
    monkeypatch.setattr(board, "DATA_FILE", str(tmp_path / "followups.json"))
    return board.app.test_client()


def test_board_loads_with_relative_sample_mix(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Follow-Up Reminder Board" in resp.get_data(as_text=True)
    # Sample seed is shifted relative to today, so the mix is stable:
    # 1 overdue, 1 due today, 3 upcoming, 1 closed on any day.
    assert board.summary(board.load_followups()) == {
        "overdue": 1, "due-today": 1, "upcoming": 3, "closed": 1}


def test_add_mark_done_and_export(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    due = (date.today() + timedelta(days=7)).isoformat()
    resp = client.post("/add", data={"contact": "Test Person", "company": "Test Co",
                                     "topic": "Test topic", "next_followup": due})
    assert resp.status_code == 302
    new = [i for i in board.load_followups() if i["contact"] == "Test Person"]
    assert len(new) == 1
    assert client.post(f"/status/{new[0]['id']}/done").status_code == 302
    assert [i for i in board.load_followups()
            if i["id"] == new[0]["id"]][0]["status"] == "done"
    resp = client.get("/export.csv")
    assert resp.status_code == 200 and "text/csv" in resp.content_type
    assert "id,contact,company,topic,next_followup,status,bucket" in resp.get_data(as_text=True)
    assert "Test Person" in resp.get_data(as_text=True)


def test_bad_input_rejected(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    due = date.today().isoformat()
    assert client.post("/add", data={"contact": "", "topic": "x",
                                     "next_followup": due}).status_code == 400
    assert client.post("/add", data={"contact": "Bad", "topic": "x",
                                     "next_followup": "2026-02-30"}).status_code == 400
    assert client.post("/add", data={"contact": "Bad", "topic": "x",
                                     "next_followup": "not-a-date"}).status_code == 400
    assert client.post("/status/1/nope").status_code == 400
    assert client.post("/status/999/done").status_code == 404


def test_classify_boundaries_and_bad_stored_date():
    today = date(2026, 11, 5)
    assert board.classify({"status": "done", "next_followup": "2026-11-01"}, today) == "closed"
    assert board.classify({"status": "replied", "next_followup": "2026-11-01"}, today) == "closed"
    assert board.classify({"status": "waiting", "next_followup": "2026-11-05"}, today) == "due-today"
    assert board.classify({"status": "waiting", "next_followup": "2026-11-06"}, today) == "upcoming"
    assert board.classify({"status": "waiting", "next_followup": "2026-11-04"}, today) == "overdue"
    assert board.classify({"status": "waiting", "next_followup": "2026-02-30"}, today) == "overdue"
    assert board.classify({}, today) == "overdue"  # missing fields: no crash


def test_malformed_store_is_clear_500_not_traceback(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    (tmp_path / "followups.json").write_text("{not json", encoding="utf-8")
    resp = client.get("/")
    assert resp.status_code == 500
    assert b"not valid JSON" in resp.data


if __name__ == "__main__":
    raise SystemExit(__import__("pytest").main([__file__, "-q"]))
