"""How much memory the container is using.

The backend used to decode publisher images here. It does not touch a pixel any
more: the browser loads the publisher's own URL and the tile covers the ones that
refuse to load. What is left is the measurement that made that decision visible,
because `ru_maxrss` reports this process's resident peak while the 512 MB limit
applies to the container, and that gap is what let an OOM kill look impossible
from the ingest summary.
"""

import os
from typing import Optional

_peak_container_mb = 0.0


def container_memory_mb() -> Optional[float]:
    """Memory the container is using, which is the number the limit applies to."""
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


def note_container_memory() -> None:
    """Remember the highest container memory seen during a run."""
    global _peak_container_mb
    value = container_memory_mb()
    if value and value > _peak_container_mb:
        _peak_container_mb = value


def peak_container_mb() -> Optional[float]:
    return round(_peak_container_mb, 1) if _peak_container_mb else None


def reset_container_peak() -> None:
    global _peak_container_mb
    _peak_container_mb = 0.0
