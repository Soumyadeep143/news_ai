/**
 * What this reader keeps for one person, kept in this browser only.
 *
 * Signal has no accounts on purpose: a news reader does not need a login, and a
 * server-side profile would mean storing reading behaviour for no product gain. So
 * saved stories, reading history and followed topics live in localStorage, are
 * labelled that way in the interface, and never leave the device. Clearing site data
 * clears them, and the Saved page says so rather than pretending otherwise.
 */

const SAVED_KEY = "signal.saved.v1";
const HISTORY_KEY = "signal.history.v1";
const FOLLOW_KEY = "signal.following.v1";

export type SavedStory = {
  id: string;
  title: string;
  category: string;
  last_published: string;
  saved_at: string;
};

export type ReadStory = {
  id: string;
  title: string;
  category: string;
  read_at: string;
};

const SAVED_LIMIT = 200;
const HISTORY_LIMIT = 100;

function read<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // A full or blocked store must not break the page: the reader simply does not
    // keep this item, and nothing else changes.
  }
}

export function savedStories(): SavedStory[] {
  return read<SavedStory[]>(SAVED_KEY, []);
}

export function isSaved(id: string): boolean {
  return savedStories().some((item) => item.id === id);
}

export function saveStory(story: { id: string; title: string; category: string; last_published: string }): void {
  const current = savedStories().filter((item) => item.id !== story.id);
  current.unshift({ ...story, saved_at: new Date().toISOString() });
  write(SAVED_KEY, current.slice(0, SAVED_LIMIT));
}

export function unsaveStory(id: string): void {
  write(SAVED_KEY, savedStories().filter((item) => item.id !== id));
}

export function history(): ReadStory[] {
  return read<ReadStory[]>(HISTORY_KEY, []);
}

export function recordRead(story: { id: string; title: string; category: string }): void {
  const current = history().filter((item) => item.id !== story.id);
  current.unshift({ ...story, read_at: new Date().toISOString() });
  write(HISTORY_KEY, current.slice(0, HISTORY_LIMIT));
}

export function clearHistory(): void {
  write(HISTORY_KEY, []);
}

export function followedTopics(): string[] {
  return read<string[]>(FOLLOW_KEY, []);
}

export function isFollowing(topic: string): boolean {
  return followedTopics().includes(topic);
}

export function toggleFollow(topic: string): string[] {
  const current = followedTopics();
  const next = current.includes(topic) ? current.filter((item) => item !== topic) : [...current, topic];
  write(FOLLOW_KEY, next);
  return next;
}
