import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, ApiError } from "../api";
import type { CategoryStat, EvalResult, Stats, Story } from "../types";
import { LeadStory } from "../components/LeadStory";
import { StoryCard } from "../components/StoryCard";
import { Filters } from "../components/Filters";
import { Rail } from "../components/Rail";
import { EmptyState, ErrorState, FeedSkeleton } from "../components/States";
import { readLastGood, saveLastGood } from "../lib/lastGood";
import { clockTime } from "../lib/format";

// A phone should not be handed twenty-four cards in one column. The first page
// is smaller there, and "load more" takes the reader further.
function pageSize(): number {
  if (typeof window === "undefined") return 24;
  return window.innerWidth < 640 ? 10 : 24;
}

export function Home() {
  const [params, setParams] = useSearchParams();
  const category = params.get("category") ?? "all";
  const rawSort = params.get("sort");
  const sort = (rawSort === "coverage" || rawSort === "relevance" ? rawSort : "latest") as
    | "latest"
    | "coverage"
    | "relevance";
  const source = params.get("source") ?? "";
  const windowDays = params.get("window") ?? "any";
  // A rolling window, computed at request time, so "last 24 hours" means the last
  // 24 hours and not "since whenever this page was built".
  // Memoised on the window alone. Computed inline, this string is a new value on
  // every render, which makes `load` a new callback on every render, which re-runs
  // the fetch effect forever: the page sat in its skeleton with the request
  // succeeding in the background.
  const since = useMemo(() => {
    const days = Number(windowDays);
    if (!Number.isFinite(days) || days <= 0) return undefined;
    return new Date(Date.now() - days * 24 * 60 * 60 * 1000).toISOString();
  }, [windowDays]);

  const query = params.get("q") ?? "";
  const [debounced, setDebounced] = useState(query);
  const [multiOnly, setMultiOnly] = useState(false);
  const [stories, setStories] = useState<Story[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [slow, setSlow] = useState(false);
  const size = useRef(pageSize());
  const [error, setError] = useState<string | null>(null);
  // The copy painted from the browser, and when it was saved. Cleared the moment
  // a live payload arrives, so the note can never outlive the staleness.
  const [asOf, setAsOf] = useState<string | null>(null);
  const [revalidating, setRevalidating] = useState(false);
  const pollDelay = useRef(60_000);
  const [stats, setStats] = useState<Stats | null>(null);
  const [categories, setCategories] = useState<CategoryStat[]>([]);
  const [evaluation, setEvaluation] = useState<EvalResult | null>(null);
  const requestId = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query.trim()), 250);
    return () => clearTimeout(timer);
  }, [query]);

  const cacheKey = `${category}|${sort}|${multiOnly ? 2 : 1}|${debounced}|${source}|${windowDays}`;

  const load = useCallback(
    async (offset: number) => {
      const id = ++requestId.current;
      if (offset === 0) setLoading(true);
      else setLoadingMore(true);
      setError(null);
      try {
        const result = await api.stories({
          category,
          q: debounced,
          sort,
          min_sources: multiOnly ? 2 : 1,
          limit: size.current,
          offset,
          lean: true,
          source: source || undefined,
          since,
        });
        if (id !== requestId.current) return;
        setTotal(result.total);
        setStories((previous) => (offset === 0 ? result.stories : [...previous, ...result.stories]));
        if (offset === 0) {
          saveLastGood(cacheKey, result);
          setAsOf(null);
          setError(null);
        }
      } catch (caught) {
        if (id !== requestId.current) return;
        // With a cached copy on screen the failure is a delay, not an outage: keep
        // the stories, keep the timestamp, and let the poll retry with backoff.
        if (storiesRef.current.length === 0) {
          setError(caught instanceof ApiError ? caught.message : "the request failed");
        }
      } finally {
        if (id === requestId.current) {
          setLoading(false);
          setLoadingMore(false);
        }
      }
    },
    [category, debounced, sort, multiOnly, source, since],
  );

  // Paint the last copy this browser saw before the network is asked anything, so
  // a slept instance costs the reader nothing but a timestamp.
  useEffect(() => {
    const cached = readLastGood<Awaited<ReturnType<typeof api.stories>>>(cacheKey);
    if (cached) {
      setStories(cached.payload.stories);
      setTotal(cached.payload.total);
      setAsOf(cached.savedAt);
      setLoading(false);
      setError(null);
    } else {
      setStories([]);
      setAsOf(null);
      setLoading(true);
    }
    void load(0);
  }, [cacheKey, load]);

  // A slept free instance can take a minute to answer the first request. Say so
  // rather than showing an unexplained skeleton.
  useEffect(() => {
    if (!loading) {
      setSlow(false);
      return;
    }
    const timer = setTimeout(() => setSlow(true), 6000);
    return () => clearTimeout(timer);
  }, [loading]);

  const storiesRef = useRef<Story[]>([]);
  useEffect(() => {
    storiesRef.current = stories;
  }, [stories]);

  /**
   * Revalidate in the background: stale-while-revalidate, with the timestamp as
   * the honest part.
   *
   * - polls on a timer, never on every render
   * - replaces the list only when the payload actually changed, so a reader's
   *   cursor does not jump and the page does not flicker
   * - pauses while the tab is hidden, so an open background tab cannot keep
   *   waking a free instance
   * - backs off on failure and keeps the last good copy on screen, because an
   *   unreachable API and an empty feed must never look the same
   */
  const revalidate = useCallback(async () => {
    if (document.visibilityState !== "visible") return;
    setRevalidating(true);
    try {
      const result = await api.stories({
        category,
        q: debounced,
        sort,
        min_sources: multiOnly ? 2 : 1,
        limit: size.current,
        offset: 0,
        lean: true,
        source: source || undefined,
        since,
      });
      const signature = (list: Story[]) => list.map((story) => `${story.id}:${story.last_published}`).join("|");
      const changed = signature(result.stories) !== signature(storiesRef.current);
      // A reader who loaded more pages keeps what they have; only the first page
      // is replaced, and only when it differs.
      if (changed && storiesRef.current.length <= size.current) {
        setStories(result.stories);
        setTotal(result.total);
      }
      saveLastGood(cacheKey, result);
      setAsOf(null);
      setError(null);
      pollDelay.current = 60_000;
    } catch {
      pollDelay.current = Math.min(pollDelay.current * 2, 300_000);
    } finally {
      setRevalidating(false);
    }
  }, [category, debounced, sort, multiOnly, cacheKey, source, since]);

  useEffect(() => {
    let timer: number | undefined;
    const schedule = () => {
      timer = window.setTimeout(async () => {
        await revalidate();
        schedule();
      }, pollDelay.current);
    };
    const onVisible = () => {
      if (document.visibilityState === "visible") void revalidate();
    };
    schedule();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      if (timer) window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [revalidate]);

  const [sourceNames, setSourceNames] = useState<string[]>([]);
  useEffect(() => {
    void api
      .sources()
      .then((result) =>
        setSourceNames(
          result.sources
            .filter((item) => item.articles > 0)
            .map((item) => item.name)
            .sort((a, b) => a.localeCompare(b)),
        ),
      )
      .catch(() => setSourceNames([]));
  }, []);

  useEffect(() => {
    void api.stats().then(setStats).catch(() => setStats(null));
    void api.categories().then((result) => setCategories(result.categories)).catch(() => setCategories([]));
    void api.evaluation().then(setEvaluation).catch(() => setEvaluation(null));
  }, []);

  const setCategory = (value: string) => {
    const next = new URLSearchParams(params);
    if (value === "all") next.delete("category");
    else next.set("category", value);
    setParams(next, { replace: true });
  };

  const setSort = (value: "latest" | "coverage" | "relevance") => {
    const next = new URLSearchParams(params);
    if (value === "latest") next.delete("sort");
    else next.set("sort", value);
    setParams(next, { replace: true });
  };

  const setSource = (value: string) => {
    const next = new URLSearchParams(params);
    if (!value) next.delete("source");
    else next.set("source", value);
    setParams(next, { replace: true });
  };

  const setWindow = (value: string) => {
    const next = new URLSearchParams(params);
    if (value === "any") next.delete("window");
    else next.set("window", value);
    setParams(next, { replace: true });
  };

  const showLead =
    !debounced && category === "all" && sort === "latest" && !multiOnly && !source && windowDays === "any" && stories.length > 0;
  const lead = showLead ? stories[0] : null;
  const grid = useMemo(() => (showLead ? stories.slice(1) : stories), [stories, showLead]);

  const filterNotes = [
    category !== "all" ? `in ${category}` : "",
    source ? `from ${source}` : "",
    windowDays !== "any" ? `published in the last ${windowDays === "1" ? "24 hours" : `${windowDays} days`}` : "",
    multiOnly ? "covered by two or more outlets" : "",
  ].filter(Boolean);
  const description = debounced
    ? `${total} ${total === 1 ? "story" : "stories"} matching “${debounced}”${filterNotes.length ? ` ${filterNotes.join(", ")}` : ""}`
    : `${total} ${total === 1 ? "story" : "stories"}${filterNotes.length ? ` ${filterNotes.join(", ")}` : ""}`;

  return (
    <>
      <a className="skip-link" href="#feed">
        Skip to stories
      </a>
      {!error && asOf && (
        <div className="shell">
          <div
            className="banner"
            role="status"
            style={{ borderColor: "var(--rule)", background: "var(--paper-sunk)", color: "var(--ink-soft)" }}
          >
            <span>
              Showing the copy saved at {clockTime(asOf)}
              {revalidating ? ", checking for newer stories now…" : ". Newer stories replace it as they arrive."}
            </span>
          </div>
        </div>
      )}
      {error && (
        <div className="shell">
          <ErrorState message={error} onRetry={() => void load(0)} />
        </div>
      )}

      {!error && loading && (
        <div className="shell section">
          {slow && (
            <div
              className="banner"
              role="status"
              style={{ borderColor: "var(--rule)", background: "var(--paper-sunk)", color: "var(--ink-soft)" }}
            >
              <span>
                Still waiting on the API. Signal runs on a free instance that sleeps when idle, so the first
                request after a quiet spell can take up to a minute while it wakes and re-reads the feeds.
              </span>
            </div>
          )}
          <FeedSkeleton />
        </div>
      )}

      {!error && stats && stats.feed_health.failed > 0 && (
        <div className="shell">
          <div className="banner" role="status">
            <span>
              {stats.feed_health.failed} of {stats.feed_health.ok + stats.feed_health.failed} feeds did not
              answer on the last pass
              {stats.feed_health.backing_off > 0
                ? `, and ${stats.feed_health.backing_off} are on a slower retry after repeated failures`
                : ""}
              . Everything else on this page is live; per-feed detail is on the Method page.
            </span>
            <span style={{ display: "flex", gap: "0.5rem" }}>
              <Link className="button button--ghost" to="/method">
                Feed detail
              </Link>
              <button
                type="button"
                className="button"
                onClick={async () => {
                  await api.refresh().catch(() => undefined);
                  window.location.reload();
                }}
              >
                Retry feeds
              </button>
            </span>
          </div>
        </div>
      )}

      {!error && !loading && (
        <div className="shell home">
          <div>
            {lead && <LeadStory story={lead} />}
            <Filters
              categories={categories}
              active={category}
              onCategory={setCategory}
              sort={sort}
              onSort={setSort}
              multiOnly={multiOnly}
              onMultiOnly={setMultiOnly}
              sources={sourceNames}
              source={source}
              onSource={setSource}
              window={windowDays}
              onWindow={setWindow}
              hasQuery={Boolean(debounced)}
            />
            <section id="feed" aria-label="Stories">
              <div className="section__head" style={{ marginTop: "1.1rem" }}>
                <h2 className="section__title">{lead ? "More stories" : "Stories"}</h2>
                <span className="section__note" aria-live="polite">
                  {description}
                </span>
              </div>

              {grid.length === 0 ? (
                <EmptyState
                  title="Nothing matches that yet"
                  body={
                    debounced
                      ? `No story in the current window matches “${debounced}”. Signal only searches what its ${stats?.sources.length ?? 31} feeds have published, so try a broader term or clear the search.`
                      : "No stories are in this filter right now. Clear the filter to see everything the feeds have published."
                  }
                  action={
                    <button
                      type="button"
                      className="button"
                      onClick={() => {
                        const next = new URLSearchParams(params);
                        next.delete("q");
                        next.delete("category");
                        setParams(next, { replace: true });
                        setMultiOnly(false);
                      }}
                    >
                      Clear filters
                    </button>
                  }
                />
              ) : (
                <div className="grid grid--three">
                  {grid.map((story, index) => (
                    <StoryCard key={story.id} story={story} eager={index < 3} />
                  ))}
                </div>
              )}

              {stories.length < total && (
                <div style={{ marginTop: "1.5rem" }}>
                  <button
                    type="button"
                    className="button button--ghost"
                    onClick={() => void load(stories.length)}
                    disabled={loadingMore}
                  >
                    {loadingMore ? "Loading…" : `Load ${Math.min(size.current, total - stories.length)} more`}
                  </button>
                </div>
              )}
            </section>
          </div>
          <Rail stats={stats} evaluation={evaluation} />
        </div>
      )}
    </>
  );
}
