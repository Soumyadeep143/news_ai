"""A refresh that never finished must be recorded as failed, not left "running".

On 16 December a run started at 08:47 and /api/status still reported it as running five and a
half hours later, so every later refresh was refused as busy and the page showed work nobody was
doing. These tests pin the rule that makes the status honest.
"""
from datetime import timedelta

from app import config, db


def _insert_run(started_at: str, status: str = "running") -> int:
    db.init_db()
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO ingest_runs (started_at, status) VALUES (?, ?)", (started_at, status)
        )
        return int(cur.lastrowid)


def test_a_run_left_open_past_the_window_is_recorded_as_failed():
    stale = db.iso(db.utcnow() - timedelta(minutes=config.INGEST_STALL_MINUTES + 30))
    run_id = _insert_run(stale)

    changed = db.reap_stalled_runs(config.INGEST_STALL_MINUTES, "stalled: test")

    assert changed >= 1
    row = [r for r in db.last_runs(20) if r["id"] == run_id][0]
    assert row["status"] == "failed"
    assert row["detail"] == "stalled: test"
    assert row["finished_at"] is not None
    # The start time is kept, so the gap stays visible instead of being tidied away.
    assert row["started_at"] == stale


def test_a_run_inside_the_window_is_left_alone():
    fresh = db.iso(db.utcnow() - timedelta(minutes=1))
    run_id = _insert_run(fresh)

    db.reap_stalled_runs(config.INGEST_STALL_MINUTES, "stalled: test")

    row = [r for r in db.last_runs(20) if r["id"] == run_id][0]
    assert row["status"] == "running"
    assert row["finished_at"] is None


def test_a_finished_run_is_not_touched():
    old = db.iso(db.utcnow() - timedelta(minutes=config.INGEST_STALL_MINUTES + 30))
    run_id = _insert_run(old, status="ok")

    db.reap_stalled_runs(config.INGEST_STALL_MINUTES, "stalled: test")

    row = [r for r in db.last_runs(20) if r["id"] == run_id][0]
    assert row["status"] == "ok"
