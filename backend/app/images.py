"""Publisher images, fetched once and served as sized WebP from our own origin.

Hotlinking a publisher's full-size JPEG costs the reader a megabyte for a card
thumbnail and gives us no control over caching. Every image here is fetched by
the server, resized to the width the page actually needs, encoded as WebP and
cached on disk and in memory.

Only public http(s) hosts are fetched: no loopback, no private ranges, no other
schemes. Anything else is refused rather than proxied.
"""

import hashlib
import io
import ipaddress
import logging
import os
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse

import threading

import httpx
from PIL import Image

from . import config

log = logging.getLogger("signal.images")

CACHE_DIR = Path(os.environ.get("NEWS_IMAGE_CACHE", "/tmp/signal-images"))
ALLOWED_WIDTHS = {320, 480, 640, 800, 1024, 1280, 1600}
# Publisher originals are routinely 8-25 MB; a 6 MB ceiling refused a quarter of
# the real corpus for no reader benefit. The download is streamed and aborted at
# this cap, and the decode stays bounded by IMAGE_MAX_PIXELS, so a larger byte
# budget costs one buffer, not a bigger picture in memory.
MAX_BYTES = int(os.environ.get("NEWS_IMAGE_MAX_BYTES", str(24 * 1024 * 1024)))
# A format Pillow cannot open (AVIF) is passed through only when it is small
# enough to be worth sending as-is; otherwise the reader gets the typographic
# tile instead of a multi-megabyte original.
PASSTHROUGH_MAX_BYTES = int(os.environ.get("NEWS_IMAGE_PASSTHROUGH_MAX_BYTES", str(1_500_000)))
MEMORY_BUDGET = 4 * 1024 * 1024

# Decoding is the expensive step and the reader path is not the warm pass: one
# page asks for twenty images at once, and with a 24 MB download cap each of
# those could hold a full original plus a decoded bitmap. Two at a time is what
# the 512 MB container can hold; the rest wait for a slot instead of decoding in
# parallel. This is the bound the ingest path had and the reader path did not.
CONCURRENCY = max(1, int(os.environ.get("NEWS_IMAGE_CONCURRENCY", "1")))
_slots = threading.BoundedSemaphore(CONCURRENCY)
SLOT_WAIT_SECONDS = float(os.environ.get("NEWS_IMAGE_SLOT_WAIT", "20"))


class Unavailable(Exception):
    """An image that could not be served.

    `definitive` separates a URL that will never work (upstream 4xx, a video
    served as an image, an original over the byte cap) from one that failed
    this time (timeout, upstream 5xx). Only definitive failures retire the URL.
    """

    def __init__(self, reason: str, definitive: bool = True) -> None:
        super().__init__(reason)
        self.reason = reason
        self.definitive = definitive

_memory: Dict[str, bytes] = {}
_memory_bytes = 0

_in_flight = 0
_peak_in_flight = 0
_in_flight_lock = threading.Lock()


def in_flight() -> int:
    with _in_flight_lock:
        return _in_flight


def peak_in_flight() -> int:
    with _in_flight_lock:
        return _peak_in_flight


def clear_cache() -> None:
    """Drop the in-memory copy of encoded images; the disk cache still serves."""
    global _memory_bytes
    with _in_flight_lock:
        _memory.clear()
        _memory_bytes = 0


def reset_peak() -> None:
    global _peak_in_flight
    with _in_flight_lock:
        _peak_in_flight = _in_flight


def allowed_url(url: str) -> bool:
    """Public http(s) only. Blocks SSRF via private hosts and odd schemes."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname
    if host in {"localhost", "metadata.google.internal"} or host.endswith(".local"):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return "." in host  # a hostname, not a bare label
    return not (address.is_private or address.is_loopback or address.is_reserved or address.is_link_local)


def _cache_key(url: str, width: int) -> str:
    return hashlib.sha1(f"{url}|{width}".encode()).hexdigest()


def _remember(key: str, payload: bytes) -> None:
    global _memory_bytes
    if key in _memory:
        return
    if _memory_bytes + len(payload) > MEMORY_BUDGET:
        _memory.clear()
        _memory_bytes = 0
    _memory[key] = payload
    _memory_bytes += len(payload)


def _encode(raw: bytes, width: int) -> Optional[bytes]:
    """Decode, downscale and re-encode. Memory is capped, not hoped for.

    A 6000x4000 JPEG is 24 million pixels: decoded as RGB that is 72 MB, and
    three of those at once is what took the 512 MB instance down. `draft()`
    makes the JPEG decoder hand back a smaller image in the first place, and
    anything above IMAGE_MAX_PIXELS is refused rather than decoded.
    """
    try:
        image = Image.open(io.BytesIO(raw))
        # draft() first: it makes the JPEG decoder hand back a reduced image and
        # updates image.size before anything is decoded. Checking the cap after it
        # lets a 48 MP original through at a fraction of the pixels, while a PNG
        # or WebP (no draft) is still refused on its header size alone.
        try:
            # Ask for a box no larger than the card will ever use. Asking for
            # width*2 x width*3 made Pillow keep a 3504x2336 decode of a 7008x4672
            # original, 8.18 MP, which the cap below then refused.
            image.draft("RGB", (width, width * 2))
        except Exception:  # noqa: BLE001 - draft is a JPEG optimisation only
            pass
        if image.width * image.height > config.IMAGE_MAX_PIXELS:
            image.close()
            return None
        image.load()
    except Exception:  # noqa: BLE001 - a broken image is not a server error
        return None
    try:
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")
        image.thumbnail((width, width * 3), Image.LANCZOS)
        out = io.BytesIO()
        image.save(out, format="WEBP", quality=80, method=4)
        return out.getvalue()
    finally:
        image.close()


def fetch_and_encode(url: str, width: int) -> Tuple[bytes, str]:
    """Return (bytes, media type) for a publisher image.

    Usually a resized WebP. Formats Pillow cannot open (AVIF, for one) pass
    through unchanged when they are small enough. Raises Unavailable when the
    image cannot be served, carrying whether the failure is definitive.
    """
    width = width if width in ALLOWED_WIDTHS else 800
    key = _cache_key(url, width)
    if key in _memory:
        return _memory[key], "image/webp"

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{key}-{width}.webp"
    if path.exists():
        payload = path.read_bytes()
        _remember(key, payload)
        return payload, "image/webp"

    if not allowed_url(url):
        log.info("refused image host: %s", url[:120])
        raise Unavailable("refused host")

    if not _slots.acquire(timeout=SLOT_WAIT_SECONDS):
        # Not a dead image: the instance is busy decoding other ones. Say so with
        # a 503 so the browser retries and nothing retires the URL.
        raise Unavailable("busy", definitive=False)

    global _in_flight, _peak_in_flight
    with _in_flight_lock:
        _in_flight += 1
        _peak_in_flight = max(_peak_in_flight, _in_flight)
    try:
        return _fetch_and_encode_locked(url, width, key, path)
    finally:
        with _in_flight_lock:
            _in_flight -= 1
        _slots.release()
        # Outside the slot: the point is to shrink the heap before the next
        # image allocates into it.
        return_memory_if_large()


# Decoding allocates large buffers and glibc keeps the freed arenas in the
# process: three bursts of twenty-four images walked the container from 188 MB to
# 512 MB without a single concurrent decode over the limit. Past this point the
# heap is handed back to the kernel after each image.
TRIM_THRESHOLD_MB = float(os.environ.get("NEWS_IMAGE_TRIM_THRESHOLD_MB", "220"))

_peak_container_mb = 0.0


def _trim_heap() -> None:
    import ctypes
    import gc

    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:  # noqa: BLE001 - glibc only; harmless elsewhere
        pass


def return_memory_if_large() -> bool:
    """Give the heap back once the container is using more than it needs."""
    value = container_memory_mb()
    if value is None or value < TRIM_THRESHOLD_MB:
        return False
    _trim_heap()
    return True


def note_container_memory() -> None:
    """Remember the highest container memory seen while images were in hand."""
    global _peak_container_mb
    value = container_memory_mb()
    if value and value > _peak_container_mb:
        _peak_container_mb = value


def peak_container_mb() -> Optional[float]:
    return round(_peak_container_mb, 1) if _peak_container_mb else None


def reset_container_peak() -> None:
    global _peak_container_mb
    _peak_container_mb = 0.0


def container_memory_mb() -> Optional[float]:
    """Memory the container is using, which is the number the limit applies to.

    `ru_maxrss` only reports this process's resident peak, so an ingest could
    read 187 MB while the container that got OOM-killed was over 512 MB. This
    reads the cgroup the process actually lives in.
    """
    for path in (
        "/sys/fs/cgroup/memory.current",  # cgroup v2
        "/sys/fs/cgroup/memory/memory.usage_in_bytes",  # cgroup v1
    ):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return round(int(handle.read().strip()) / (1024 * 1024), 1)
        except (OSError, ValueError):
            continue
    return None


def _download(url: str) -> Tuple[bytes, str]:
    """Fetch an image, streaming it so a huge original cannot fill memory.

    Raises Unavailable with the reason, and says whether retrying could help.
    """
    try:
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            with client.stream(
                "GET",
                url,
                headers={"User-Agent": config.USER_AGENT, "Accept": "image/*"},
            ) as response:
                return _read_response(response)
    except httpx.HTTPError as exc:
        raise Unavailable(f"fetch failed: {type(exc).__name__}", definitive=False) from exc


def _read_response(response) -> Tuple[bytes, str]:
    """Validate a streaming response and read it under the byte cap."""
    if response.status_code >= 400:
        raise Unavailable(
            f"upstream {response.status_code}",
            definitive=response.status_code < 500,
        )
    content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
    if not content_type.startswith("image/"):
        # WIRED serves an MP4 clip at some of its image URLs.
        raise Unavailable(f"not an image: {content_type or 'unknown'}")
    declared = int(response.headers.get("content-length") or 0)
    if declared > MAX_BYTES:
        raise Unavailable(f"too large: {declared} bytes")
    chunks = []
    total = 0
    for chunk in response.iter_bytes(65536):
        total += len(chunk)
        if total > MAX_BYTES:
            raise Unavailable(f"too large: over {MAX_BYTES} bytes")
        chunks.append(chunk)
    if not chunks:
        raise Unavailable("empty body")
    return b"".join(chunks), content_type


def _fetch_and_encode_locked(url: str, width: int, key: str, path: Path) -> Tuple[bytes, str]:
    raw, content_type = _download(url)
    note_container_memory()  # the original is in memory right now
    payload = _encode(raw, width)
    note_container_memory()  # and the decoded bitmap was too
    if payload is None:
        # Not decodable here (AVIF and friends), or refused on pixel count. The
        # publisher's own bytes go out only when they are small enough to send.
        if len(raw) <= PASSTHROUGH_MAX_BYTES:
            return raw, content_type
        raise Unavailable("undecodable or over the pixel cap")
    try:
        path.write_bytes(payload)
    except OSError:
        pass
    _remember(key, payload)
    return payload, "image/webp"


def warm(urls: list, width: int = 800, workers: int = 2) -> int:
    """Pre-encode the images a page will ask for first, a couple at a time."""
    import gc
    from concurrent.futures import ThreadPoolExecutor

    reset_peak()

    def work(url: str) -> int:
        try:
            fetch_and_encode(url, width)
            return 1
        except Unavailable:
            return 0

    targets = [url for url in urls if url]
    warmed = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(targets), 10):
            warmed += sum(pool.map(work, targets[start : start + 10]))
            gc.collect()
    return warmed
