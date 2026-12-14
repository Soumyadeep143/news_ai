import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";
import type { Digest } from "../types";
import { ErrorState } from "../components/States";
import { clockTime, longDate, plural, timeAgo } from "../lib/format";

/**
 * The digest is built from the corpus, not written by a model.
 *
 * Everything on this page is countable: the window it searched, how many stories
 * fell inside it, and how many were considered at all. An empty window says so
 * rather than filling the space.
 */
export function DigestPage() {
  const [period, setPeriod] = useState<"daily" | "weekly">("daily");
  const [digest, setDigest] = useState<Digest | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .digest(period)
      .then(setDigest)
      .catch((caught) => setError(caught instanceof ApiError ? caught.message : "the request failed"))
      .finally(() => setLoading(false));
  }, [period]);

  return (
    <div className="shell section">
      <span className="kicker">Digest</span>
      <h1 className="page__title">What moved in AI, in one page</h1>
      <p className="page__lede">
        Built from the same clustered corpus the front page reads. No model writes this and no story is
        added: the window, the rule and the counts are all shown.
      </p>

      <div className="segmented" role="group" aria-label="Digest period" style={{ margin: "1rem 0 1.6rem" }}>
        <button type="button" aria-pressed={period === "daily"} onClick={() => setPeriod("daily")}>
          Last 24 hours
        </button>
        <button type="button" aria-pressed={period === "weekly"} onClick={() => setPeriod("weekly")}>
          Last 7 days
        </button>
      </div>

      {loading && (
        <div aria-busy="true">
          <div className="skeleton" style={{ height: "1rem", width: "40%", marginBottom: "1rem" }} />
          <div className="skeleton" style={{ height: "12rem", width: "100%" }} />
        </div>
      )}

      {!loading && error && <ErrorState message={error} onRetry={() => setPeriod(period)} />}

      {!loading && !error && digest && (
        <>
          <p className="section__note" aria-live="polite">
            {plural(digest.stories_in_window, "story")} published inside the window, from{" "}
            {plural(digest.considered, "story")} considered. Window opened {clockTime(digest.window_start)}{" "}
            on {longDate(new Date(digest.window_start))}.
          </p>
          <p className="related__note">{digest.window_rule}.</p>

          {digest.sections.length === 0 && (
            <div className="empty" style={{ marginTop: "1.5rem" }}>
              <h3>Nothing published in this window</h3>
              <p>
                The corpus has {plural(digest.considered, "story")}, but none of them was published in
                the last {digest.period === "daily" ? "24 hours" : "7 days"}. The wider digest will have
                more, and the front page always shows the latest.
              </p>
            </div>
          )}

          {digest.sections.map((section) => (
            <section key={section.category} className="digest__section" aria-label={section.category}>
              <h2 className="section__title" style={{ marginTop: "2rem" }}>
                {section.category}
                <span className="section__note" style={{ marginLeft: "0.6rem" }}>
                  {plural(section.stories_in_window, "story")} in the window
                </span>
              </h2>
              <ol className="digest__list">
                {section.stories.map((story) => (
                  <li key={story.id}>
                    <Link to={`/story/${story.id}`}>{story.title}</Link>
                    <span className="related__meta">
                      {plural(story.source_count, "outlet")}
                      {story.sources.length > 0 ? ` · ${story.sources.join(", ")}` : ""} ·{" "}
                      {timeAgo(story.last_published)}
                    </span>
                  </li>
                ))}
              </ol>
            </section>
          ))}
        </>
      )}
    </div>
  );
}
