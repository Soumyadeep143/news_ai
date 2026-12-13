/**
 * The last good payload, kept in the browser.
 *
 * The API runs on a free instance that sleeps, so a first visit can wait twenty
 * to forty seconds for a container to wake and ingest. This keeps the last copy
 * the reader actually saw, so the front page paints real headlines immediately
 * and says how old they are, instead of showing a skeleton and hoping.
 *
 * Every entry carries the time it was saved. Nothing here is presented as live:
 * the caller shows the age next to it and replaces it the moment a fresh payload
 * arrives.
 */

type Entry<T> = { savedAt: string; payload: T };

const PREFIX = "signal:last-good:";
// localStorage is 5 MB in most browsers. A stories payload is tens of kilobytes;
// anything near this cap means something unexpected, so skip rather than throw.
const MAX_BYTES = 512 * 1024;

export function readLastGood<T>(key: string): Entry<T> | null {
  try {
    const raw = window.localStorage.getItem(PREFIX + key);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Entry<T>;
    if (!parsed?.savedAt || parsed.payload === undefined) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveLastGood<T>(key: string, payload: T): string | null {
  const savedAt = new Date().toISOString();
  try {
    const serialized = JSON.stringify({ savedAt, payload } satisfies Entry<T>);
    if (serialized.length > MAX_BYTES) return null;
    window.localStorage.setItem(PREFIX + key, serialized);
    return savedAt;
  } catch {
    // Private mode, a full quota, or a disabled store: the page still works, it
    // just cannot paint from a previous visit.
    return null;
  }
}

export function clearLastGood(key: string): void {
  try {
    window.localStorage.removeItem(PREFIX + key);
  } catch {
    // nothing to do
  }
}
