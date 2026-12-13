import { Link } from "react-router-dom";
import type { Stats } from "../types";
import { percent, plural, timeAgo } from "../lib/format";

export function Rail({
  stats,
  evaluation,
}: {
  stats: Stats | null;
  evaluation: { precision: number; recall: number; pairs: number } | null;
}) {
  return (
    <aside className="rail home__rail" aria-label="Context">
      <section className="panel">
        <h2 className="panel__title">Most covered</h2>
        <ol className="ranked">
          {(stats?.top_stories ?? []).slice(0, 5).map((story, index) => (
            <li key={story.id}>
              <span className="ranked__num">{index + 1}</span>
              <span>
                <Link to={`/story/${story.id}`} className="ranked__title">
                  {story.title}
                </Link>
                <span className="ranked__meta">
                  {plural(story.source_count, "outlet")} · {plural(story.article_count, "article")}
                </span>
              </span>
            </li>
          ))}
          {!stats && <li className="ranked__meta">Loading…</li>}
        </ol>
      </section>

      <section className="panel">
        <h2 className="panel__title">By the numbers</h2>
        <dl className="stat-list">
          <div>
            <dt>Stories in the window</dt>
            <dd>{stats?.stories ?? "—"}</dd>
          </div>
          <div>
            <dt>Articles read</dt>
            <dd>{stats?.articles ?? "—"}</dd>
          </div>
          <div>
            <dt>Covered by 2+ outlets</dt>
            <dd>{stats?.multi_source_stories ?? "—"}</dd>
          </div>
          <div>
            <dt>Largest single story</dt>
            <dd>{stats ? `${stats.largest_story_sources} outlets` : "—"}</dd>
          </div>
          <div>
            <dt>Stories with a source image</dt>
            <dd>{stats ? percent(stats.stories_with_image / Math.max(stats.stories, 1)) : "—"}</dd>
          </div>
        </dl>
      </section>

      <section className="panel">
        <h2 className="panel__title">Measured clustering</h2>
        {evaluation ? (
          <>
            <p style={{ margin: "0 0 0.5rem", fontSize: "0.82rem", color: "var(--muted)" }}>
              On {evaluation.pairs} hand-labelled headline pairs, run against the live corpus:
            </p>
            <dl className="stat-list">
              <div>
                <dt>Precision</dt>
                <dd>{percent(evaluation.precision)}</dd>
              </div>
              <div>
                <dt>Recall</dt>
                <dd>{percent(evaluation.recall)}</dd>
              </div>
            </dl>
            <p style={{ margin: "0.6rem 0 0", fontSize: "0.8rem" }}>
              <Link to="/method" className="tap" style={{ color: "var(--accent-ink)" }}>
                How the merge rule works →
              </Link>
            </p>
          </>
        ) : (
          <p style={{ fontSize: "0.82rem", color: "var(--muted)" }}>Measuring…</p>
        )}
      </section>

      <section className="panel">
        <h2 className="panel__title">Source health</h2>
        {stats ? (
          <>
            <p style={{ margin: "0 0 0.4rem", fontSize: "0.84rem" }}>
              <strong>{stats.feed_health.ok}</strong> of {stats.feed_health.ok + stats.feed_health.failed} feeds
              answered on the last pass
              {stats.feed_health.failed > 0 ? `, ${stats.feed_health.failed} failed` : ""}.
            </p>
            <p style={{ margin: 0, fontSize: "0.78rem", color: "var(--muted)" }}>
              Most recent fetch {timeAgo(stats.feed_health.newest_fetch)} · oldest{" "}
              {timeAgo(stats.feed_health.oldest_fetch)}.{" "}
              <Link to="/method" className="tap" style={{ color: "var(--accent-ink)" }}>
                Per-feed detail →
              </Link>
            </p>
          </>
        ) : (
          <p style={{ fontSize: "0.82rem", color: "var(--muted)" }}>Loading…</p>
        )}
      </section>

      <section className="panel">
        <h2 className="panel__title">Feeds</h2>
        <ul className="ranked">
          {(stats?.sources ?? []).slice(0, 8).map((source) => (
            <li key={source.id} style={{ gridTemplateColumns: "1fr auto" }}>
              <span className="ranked__title">{source.name}</span>
              <span className="ranked__meta" style={{ marginTop: 0 }}>
                {source.articles}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
