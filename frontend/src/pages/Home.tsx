import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, ApiError } from "../api";
import type { CategoryStat, EvalResult, Stats, Story } from "../types";
import { LeadStory } from "../components/LeadStory";
import { StoryCard } from "../components/StoryCard";
import { Filters } from "../components/Filters";
import { Rail } from "../components/Rail";
import { EmptyState, ErrorState, FeedSkeleton } from "../components/States";

// A phone should not be handed twenty-four cards in one column. The first page
// is smaller there, and "load more" takes the reader further.
function pageSize(): number {
  if (typeof window === "undefined") return 24;
  return window.innerWidth < 640 ? 10 : 24;
}

export function Home() {
  const [params, setParams] = useSearchParams();
  const category = params.get("category") ?? "all";
  const sort = (params.get("sort") === "coverage" ? "coverage" : "latest") as "latest" | "coverage";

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
  const [stats, setStats] = useState<Stats | null>(null);
  const [categories, setCategories] = useState<CategoryStat[]>([]);
  const [evaluation, setEvaluation] = useState<EvalResult | null>(null);
  const requestId = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query.trim()), 250);
    return () => clearTimeout(timer);
  }, [query]);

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
        });
        if (id !== requestId.current) return;
        setTotal(result.total);
        setStories((previous) => (offset === 0 ? result.stories : [...previous, ...result.stories]));
      } catch (caught) {
        if (id !== requestId.current) return;
        setError(caught instanceof ApiError ? caught.message : "the request failed");
      } finally {
        if (id === requestId.current) {
          setLoading(false);
          setLoadingMore(false);
        }
      }
    },
    [category, debounced, sort, multiOnly],
  );

  useEffect(() => {
    void load(0);
  }, [load]);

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

  const setSort = (value: "latest" | "coverage") => {
    const next = new URLSearchParams(params);
    if (value === "latest") next.delete("sort");
    else next.set("sort", value);
    setParams(next, { replace: true });
  };

  const showLead = !debounced && category === "all" && sort === "latest" && !multiOnly && stories.length > 0;
  const lead = showLead ? stories[0] : null;
  const grid = useMemo(() => (showLead ? stories.slice(1) : stories), [stories, showLead]);

  const description = debounced
    ? `${total} ${total === 1 ? "story" : "stories"} matching “${debounced}”`
    : `${total} ${total === 1 ? "story" : "stories"}${category !== "all" ? ` in ${category}` : ""}${
        multiOnly ? " covered by two or more outlets" : ""
      }`;

  return (
    <>
      <a className="skip-link" href="#feed">
        Skip to stories
      </a>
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
