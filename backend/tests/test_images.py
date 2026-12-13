"""The image proxy's failure modes, one test per real failure seen in production.

Each case here is a URL that came back 404 from the live proxy: a 25 MB Getty
original, a 9.9 MB Politico original, a WIRED URL that serves an MP4 clip, and
a host that answers 403 to anything.
"""

import io

import httpx
import pytest
from PIL import Image

from app import config, images


class FakeResponse:
    """Just enough of an httpx streaming response for _read_response."""

    def __init__(self, status_code=200, content_type="image/jpeg", body=b"", declared=None):
        self.status_code = status_code
        self.headers = {"content-type": content_type}
        if declared is not None:
            self.headers["content-length"] = str(declared)
        self._body = body

    def iter_bytes(self, chunk_size=65536):
        for start in range(0, len(self._body), chunk_size):
            yield self._body[start : start + chunk_size]


def big_jpeg(width=4000, height=3000) -> bytes:
    image = Image.effect_noise((width, height), 90).convert("RGB")
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=92)
    return out.getvalue()


def test_a_large_original_is_resized_instead_of_refused():
    raw = big_jpeg()
    assert len(raw) > 6 * 1024 * 1024, "the fixture must be bigger than the old 6 MB cap"
    encoded = images._encode(raw, 480)
    assert encoded is not None, "a 12 MP publisher JPEG must still produce a thumbnail"
    assert len(encoded) < 200_000, "and it must come out as a small WebP"
    with Image.open(io.BytesIO(encoded)) as out:
        assert out.format == "WEBP"
        assert out.width <= 480


def test_a_32mp_original_decodes_below_the_cap():
    # ZDNet's drwaiting-GettyImages-2295366323.jpg: 7008x4672, 25 MB. The first
    # version of this fix asked Pillow for a draft box of width*2 x width*3, which
    # made it decode at 3504x2336 (8.18 MP) and the 8 MP cap then refused the
    # image. The draft box is now no larger than the card needs.
    raw = big_jpeg(7008, 4672)
    encoded = images._encode(raw, 480)
    assert encoded is not None, "a 32 MP publisher original must still be servable"
    assert len(encoded) < 200_000


def test_a_pixel_bomb_is_still_refused():
    # A PNG cannot use draft(), so the cap has to hold on the header size alone.
    image = Image.effect_noise((4000, 4000), 90).convert("RGB")
    out = io.BytesIO()
    image.save(out, format="PNG")
    assert images._encode(out.getvalue(), 480) is None


def test_a_video_at_an_image_url_is_a_definitive_failure():
    response = FakeResponse(content_type="video/mp4", body=b"\x00" * 2048)
    with pytest.raises(images.Unavailable) as caught:
        images._read_response(response)
    assert caught.value.definitive is True


def test_a_forbidden_host_is_a_definitive_failure():
    with pytest.raises(images.Unavailable) as caught:
        images._read_response(FakeResponse(status_code=403))
    assert caught.value.definitive is True


def test_a_server_error_is_worth_retrying():
    with pytest.raises(images.Unavailable) as caught:
        images._read_response(FakeResponse(status_code=503))
    assert caught.value.definitive is False


def test_an_original_over_the_byte_cap_is_a_definitive_failure():
    response = FakeResponse(declared=images.MAX_BYTES + 1, body=b"\x00" * 16)
    with pytest.raises(images.Unavailable) as caught:
        images._read_response(response)
    assert caught.value.definitive is True


def test_a_stream_that_grows_past_the_cap_is_aborted():
    body = b"\x00" * (images.MAX_BYTES + 1)
    with pytest.raises(images.Unavailable) as caught:
        images._read_response(FakeResponse(body=body))
    assert caught.value.definitive is True


def test_a_timeout_is_not_definitive(monkeypatch):
    def boom(*args, **kwargs):
        raise httpx.ConnectTimeout("too slow")

    monkeypatch.setattr(httpx.Client, "stream", boom)
    with pytest.raises(images.Unavailable) as caught:
        images._download("https://example.com/a.jpg")
    assert caught.value.definitive is False


def test_the_byte_cap_is_larger_than_the_old_six_megabytes():
    assert images.MAX_BYTES >= 16 * 1024 * 1024
    assert config.IMAGE_MAX_PIXELS <= 8_000_000, "decode stays capped however big the download is"


def test_reader_requests_do_not_decode_in_parallel(monkeypatch):
    """A page asks for twenty images at once; the container can hold two.

    The ingest path was bounded and the reader path was not, which is how a
    container that reported 187 MB in its own summary was OOM-killed at a 512 MB
    limit while a reader was on the page.
    """
    import threading
    import time

    active = {"now": 0, "peak": 0}
    lock = threading.Lock()

    def slow(url, width, key, path):
        with lock:
            active["now"] += 1
            active["peak"] = max(active["peak"], active["now"])
        time.sleep(0.05)
        with lock:
            active["now"] -= 1
        return b"webp-bytes", "image/webp"

    monkeypatch.setattr(images, "_fetch_and_encode_locked", slow)
    urls = [f"https://example.com/parallel-{i}.jpg" for i in range(8)]
    threads = [threading.Thread(target=images.fetch_and_encode, args=(url, 480)) for url in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert active["peak"] <= images.CONCURRENCY, f"decoded {active['peak']} at once"
    assert active["peak"] >= 1


def test_a_busy_decoder_is_not_a_dead_image(monkeypatch):
    monkeypatch.setattr(images, "SLOT_WAIT_SECONDS", 0.05)
    taken = [images._slots.acquire(timeout=0) for _ in range(images.CONCURRENCY)]
    assert all(taken)
    try:
        with pytest.raises(images.Unavailable) as caught:
            images.fetch_and_encode("https://example.com/queue-me.jpg", 480)
        assert caught.value.reason == "busy"
        assert caught.value.definitive is False, "a busy instance must not retire the URL"
    finally:
        for _ in taken:
            images._slots.release()


def test_container_memory_is_reported_when_the_kernel_exposes_it():
    value = images.container_memory_mb()
    assert value is None or (isinstance(value, float) and value > 0)


def test_the_heap_is_handed_back_when_the_container_is_large(monkeypatch):
    calls = []
    monkeypatch.setattr(images, "_trim_heap", lambda: calls.append(1))

    monkeypatch.setattr(images, "container_memory_mb", lambda: 420.0)
    assert images.return_memory_if_large() is True
    assert calls == [1], "a container over the threshold must release its arenas"

    monkeypatch.setattr(images, "container_memory_mb", lambda: 120.0)
    assert images.return_memory_if_large() is False
    assert calls == [1], "and must not trim on every request when it is small"


def test_the_trim_threshold_is_below_the_container_limit():
    assert 0 < images.TRIM_THRESHOLD_MB <= 400, "the limit is 512 MB; trim well before it"
