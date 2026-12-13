import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Every test runs against a throwaway database.
_tmp = tempfile.mkdtemp(prefix="signal-tests-")
os.environ["NEWS_DB_PATH"] = os.path.join(_tmp, "test.db")
os.environ["NEWS_REFRESH_MINUTES"] = "100000"

import pytest  # noqa: E402

from app import config, db  # noqa: E402


@pytest.fixture()
def clean_db():
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
    db._initialised = False
    db.init_db()
    db.sync_sources()
    yield
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
    db._initialised = False


@pytest.fixture()
def api_client(monkeypatch):
    """A TestClient whose startup does not touch the network."""
    from fastapi.testclient import TestClient

    from app import ingest, main

    monkeypatch.setattr(ingest, "ensure_fresh", lambda: None)
    monkeypatch.setattr(ingest, "start_scheduler", lambda minutes: None)
    with TestClient(main.app) as client:
        yield client
