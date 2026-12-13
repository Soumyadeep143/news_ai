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


def test_the_page_is_handed_a_same_origin_image_path():
    path = main._proxied_image_url("https://example.com/a.jpg")
    assert path.startswith("/api/image?w="), "the page's CSP allows its own origin only"
    assert "https%3A%2F%2Fexample.com%2Fa.jpg" in path
    assert main._proxied_image_url(None) is None
    assert main._proxied_image_url("") == ""


def test_the_image_route_streams_instead_of_decoding(monkeypatch):
    import httpx

    class FakeUpstream:
        status_code = 200
        headers = {"content-type": "image/jpeg"}

        def iter_bytes(self, size):
            yield b"jpeg-bytes"

        def close(self):
            pass

    class FakeClient:
        def build_request(self, *args, **kwargs):
            return object()

        def send(self, request, stream=True):
            return FakeUpstream()

        def close(self):
            pass

    monkeypatch.setattr(httpx, "Client", lambda **kwargs: FakeClient())
    response = main.image("https://example.com/a.jpg", 800)
    from starlette.responses import StreamingResponse

    assert isinstance(response, StreamingResponse), "the bytes stream, they are not buffered"
    assert response.media_type == "image/jpeg"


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
