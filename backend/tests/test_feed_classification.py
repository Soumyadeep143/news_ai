"""A feed that answers 200 with nothing in it is not healthy.

The dashboard used to count every 200 as "ok", so a source that returned an empty document sat
in the healthy column and contributed no article. That is the silent half of a feed outage.
"""
from app.ingest import classify_feed


def test_a_feed_with_entries_is_ok():
    assert classify_feed("ok", 12) == "ok"


def test_a_feed_with_no_entries_is_empty_not_ok():
    assert classify_feed("ok", 0) == "empty"


def test_a_failed_fetch_keeps_its_own_status():
    assert classify_feed("error", 0) == "error"
