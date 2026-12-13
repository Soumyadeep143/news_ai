"""Container memory, the number the 512 MB limit applies to.

The image decode path that this module used to measure is gone: the browser loads
publisher URLs directly. These tests cover what remains, plus the absence of the
proxy, because "we removed the thing that leaked" is a claim worth asserting.
"""

from app import main, memory


def test_container_memory_is_reported_when_the_kernel_exposes_it():
    value = memory.container_memory_mb()
    assert value is None or (isinstance(value, float) and value > 0)


def test_the_peak_tracks_the_high_water_mark(monkeypatch):
    readings = iter([180.0, 320.0, 210.0])
    monkeypatch.setattr(memory, "container_memory_mb", lambda: next(readings))
    memory.reset_container_peak()
    for _ in range(3):
        memory.note_container_memory()
    assert memory.peak_container_mb() == 320.0


def test_the_image_route_redirects_instead_of_decoding():
    from fastapi.responses import Response

    response = main.image("https://example.com/a.jpg", 480)
    assert isinstance(response, Response)
    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/a.jpg"


def test_the_image_route_refuses_private_hosts():
    from fastapi import HTTPException
    import pytest

    for url in ("http://127.0.0.1/a.png", "http://10.0.0.5/a.png", "file:///etc/passwd"):
        with pytest.raises(HTTPException):
            main.image(url, 480)


def test_no_decode_path_is_left_in_the_backend():
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1] / "app"
    for name in ("images.py",):
        assert not (root / name).exists(), f"{name} must not come back"
    assert not hasattr(main, "images")


def test_health_reports_container_memory(tmp_path, monkeypatch):
    monkeypatch.setenv("NEWS_DB", str(tmp_path / "health.db"))
    from app import db

    db.init_db()
    payload = main.health()
    assert "container_memory_mb" in payload
    assert payload["status"] == "ok"
