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

import httpx
from PIL import Image

from . import config

log = logging.getLogger("signal.images")

CACHE_DIR = Path(os.environ.get("NEWS_IMAGE_CACHE", "/tmp/signal-images"))
ALLOWED_WIDTHS = {320, 480, 640, 800, 1024, 1280, 1600}
MAX_BYTES = 6 * 1024 * 1024
MEMORY_BUDGET = 8 * 1024 * 1024

_memory: Dict[str, bytes] = {}
_memory_bytes = 0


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
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except Exception:  # noqa: BLE001 - a broken image is not a server error
        return None
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGB")
    image.thumbnail((width, width * 3), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, format="WEBP", quality=80, method=4)
    return out.getvalue()


def fetch_and_encode(url: str, width: int) -> Optional[Tuple[bytes, str]]:
    """Return (bytes, media type) for a publisher image, or None.

    Usually that is a resized WebP. Formats Pillow cannot open (AVIF, for one)
    are passed through unchanged rather than dropped: the publisher's own bytes
    are still a real image, and a modern format is already small.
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
        return None

    try:
        with httpx.Client(timeout=12, follow_redirects=True) as client:
            response = client.get(
                url,
                headers={"User-Agent": config.USER_AGENT, "Accept": "image/*"},
            )
        if response.status_code >= 400:
            return None
        if not response.headers.get("content-type", "").startswith("image/"):
            return None
        declared = int(response.headers.get("content-length") or 0)
        if declared > MAX_BYTES or len(response.content) > MAX_BYTES:
            return None
    except httpx.HTTPError:
        return None

    content_type = response.headers.get("content-type", "image/jpeg").split(";")[0]
    payload = _encode(response.content, width)
    if payload is None:
        # Not decodable here (AVIF and friends): pass the publisher's bytes on.
        return response.content, content_type
    try:
        path.write_bytes(payload)
    except OSError:
        pass
    _remember(key, payload)
    return payload, "image/webp"


def warm(urls: list, width: int = 800) -> int:
    """Pre-encode the images a page will ask for first."""
    from concurrent.futures import ThreadPoolExecutor

    def work(url: str) -> int:
        return 1 if fetch_and_encode(url, width) else 0

    with ThreadPoolExecutor(max_workers=6) as pool:
        return sum(pool.map(work, [url for url in urls if url]))
