"""The last known corpus, shipped with the code.

The corpus lives in SQLite on the container's ephemeral disk, so a cold start
begins with an empty database and the boot ingest takes 20-40 seconds to fill it.
For that window the API used to answer with zero stories, which is what a visitor
saw: an empty front page on a sleeping free instance.

This module carries a small snapshot of the real corpus in the image. When the
database is empty, the API answers from it immediately and marks the payload
`stale` with the time it was captured, so the page paints real headlines with an
honest timestamp instead of nothing at all. The boot ingest replaces it within
the minute.

Refresh it with `python -m app.snapshot --from https://<api>` (see the bottom of
this file) whenever it starts to feel old; nothing depends on it being current,
only on it being real.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

log = logging.getLogger("signal.snapshot")

PATH = Path(__file__).resolve().parent / "corpus_snapshot.json"

_state: Dict = {}
_loaded = False


def _load() -> Dict:
    global _state, _loaded
    if _loaded:
        return _state
    _loaded = True
    try:
        with open(PATH, "r", encoding="utf-8") as handle:
            _state = json.load(handle)
    except (OSError, ValueError) as exc:
        log.warning("no usable snapshot: %s", exc)
        _state = {}
    return _state


def captured_at() -> Optional[str]:
    return _load().get("captured_at")


def available() -> bool:
    return bool(_load().get("stories", {}).get("stories"))


def _matches(story: Dict, category: Optional[str], query: Optional[str]) -> bool:
    if category and category.lower() != "all" and (story.get("category") or "").lower() != category.lower():
        return False
    if query:
        needle = query.strip().lower()
        haystack = " ".join(
            [
                story.get("title") or "",
                story.get("summary") or "",
                " ".join(story.get("sources") or []),
            ]
        ).lower()
        if needle not in haystack:
            return False
    return True


def stories(
    category: Optional[str] = None,
    query: Optional[str] = None,
    sort: str = "latest",
    min_sources: int = 1,
    limit: int = 24,
    offset: int = 0,
) -> Dict:
    payload = _load().get("stories", {})
    rows: List[Dict] = [
        story
        for story in payload.get("stories", [])
        if (story.get("source_count") or 0) >= min_sources and _matches(story, category, query)
    ]
    if sort == "coverage":
        rows.sort(key=lambda story: (-(story.get("source_count") or 0), story.get("last_published") or ""))
    else:
        rows.sort(key=lambda story: story.get("last_published") or "", reverse=True)
    return {
        "total": len(rows),
        "limit": limit,
        "offset": offset,
        "query": query or "",
        "category": category or "all",
        "sort": sort,
        "stories": rows[offset : offset + limit],
        "stale": True,
        "as_of": captured_at(),
        "note": "The service is starting up. This is the last corpus snapshot, not a live read.",
    }


def categories() -> Dict:
    payload = _load().get("categories", {})
    return {
        **payload,
        "stale": True,
        "as_of": captured_at(),
        "note": "The service is starting up. These counts come from the last corpus snapshot.",
    }


def refresh(source: str) -> None:
    """Rewrite the snapshot from a running API. Run by hand, not at runtime."""
    import urllib.request

    def get(path: str) -> Dict:
        with urllib.request.urlopen(f"{source.rstrip('/')}{path}", timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    from datetime import datetime, timezone

    snapshot = {
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": f"snapshot of {source}",
        "stories": get("/api/stories?limit=60&lean=true"),
        "categories": get("/api/categories"),
    }
    PATH.write_text(json.dumps(snapshot), encoding="utf-8")
    print(f"wrote {PATH} with {len(snapshot['stories'].get('stories', []))} stories")


if __name__ == "__main__":
    import sys

    target = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else "http://localhost:8000"
    refresh(target)
