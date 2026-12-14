export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "unknown";
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "unknown";
  const seconds = Math.max(0, Math.round((Date.now() - then) / 1000));
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hr${hours === 1 ? "" : "s"} ago`;
  const days = Math.round(hours / 24);
  if (days < 7) return `${days} day${days === 1 ? "" : "s"} ago`;
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function clockTime(iso: string | null | undefined): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

export function longDate(date = new Date()): string {
  return date.toLocaleDateString(undefined, {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export function percent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

/**
 * Plurals that adding an "s" gets wrong. "story" shipped as "storys" on the
 * digest page for a while, because the default here was `${one}s` and nobody
 * read the rendered page. Add a word here rather than at the call site.
 */
const IRREGULAR_PLURALS: Record<string, string> = {
  story: "stories",
};

export function plural(count: number, one: string, many = IRREGULAR_PLURALS[one] ?? `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

/**
 * Split a trailing "(Author/Outlet)" attribution off a headline for display.
 *
 * Techmeme-style feeds publish the credit inside the title: "... (Connie
 * Loizos/TechCrunch)". It is the publisher's own text, so it is never removed - it
 * is only rendered smaller and muted, which stops one long credit from dominating a
 * display headline. The words and their order are unchanged.
 */
export function splitAttribution(title: string): { main: string; attribution: string | null } {
  const match = /^(.*\S)\s+(\([^()]{2,60}\/[^()]{2,40}\))\s*$/.exec(title ?? "");
  if (!match) return { main: title ?? "", attribution: null };
  return { main: match[1], attribution: match[2] };
}
