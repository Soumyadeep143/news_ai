import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import type { RelatedResponse, StoryDetail } from "../types";
import { Media } from "../components/Media";
import { SourceChip } from "../components/SourceChip";
import { ErrorState } from "../components/States";
import { percent, plural, timeAgo } from "../lib/format";
import { SaveButton } from "../components/SaveButton";
import { isFollowing, recordRead, toggleFollow } from "../lib/library";

export function StoryPage() {
  const { id } = useParams<{ id: string }>();
  const [story, setStory] = useState<StoryDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [related, setRelated] = useState<RelatedResponse | null>(null);
  const [following, setFollowing] = useState(false);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    window.scrollTo({ top: 0 });
    api
      .story(id)
      .then((payload) => {
        setStory(payload);
        // Reading history is the reader's own, kept in this browser: no request,
        // no profile on the server.
        recordRead({ id: payload.id, title: payload.title, category: payload.category });
        setFollowing(isFollowing(payload.category));
      })
      .catch((caught) => setError(caught instanceof ApiError ? caught.message : "the request failed"))
      .finally(() => setLoading(false));
    setRelated(null);
    api
      .related(id, 5)
      .then(setRelated)
      .catch(() => setRelated(null));
  }, [id]);

  if (loading) {
    return (
      <div className="shell section" aria-busy="true">
        <div className="skeleton" style={{ height: "2.5rem", width: "70%", marginBottom: "1rem" }} />
        <div className="skeleton" style={{ height: "1rem", width: "40%", marginBottom: "2rem" }} />
        <div className="skeleton" style={{ height: "22rem", width: "100%" }} />
      </div>
    );
  }

  if (error || !story) {
    return (
      <div className="shell section">
        <ErrorState message={error ?? "That story is not in the current window"} onRetry={() => id && api.story(id).then(setStory)} />
        <p style={{ marginTop: "1rem" }}>
          <Link to="/" style={{ color: "var(--accent-ink)" }}>
            ← Back to the front page
          </Link>
        </p>
      </div>
    );
  }

  const brands = new Map<string, string>();
  for (const article of story.articles) brands.set(article.source.name, article.source.brand);

  return (
    <article className="shell article">
      <div className="article__head">
        <span className="kicker">
          <Link to={`/?category=${encodeURIComponent(story.category)}`}>{story.category}</Link>
          <button
            type="button"
            className="follow-button"
            aria-pressed={following}
            onClick={() => setFollowing(toggleFollow(story.category) .includes(story.category))}
          >
            {following ? "Following" : "Follow topic"}
          </button>
          <span className="dot" aria-hidden="true" />
          {plural(story.source_count, "outlet")}
          <span className="dot" aria-hidden="true" />
          {plural(story.article_count, "article")}
        </span>
        <h1 className="article__title">{story.title}</h1>
        {story.summary && <p className="article__dek">{story.summary}</p>}
        <div className="meta">
          <span>
            First report <strong>{timeAgo(story.first_published)}</strong>
          </span>
          <span className="dot" aria-hidden="true" />
          <span>
            Latest published <strong>{timeAgo(story.last_published)}</strong>
          </span>
        </div>
        <div className="article__actions">
          <SaveButton story={story} />
          <span className="related__note">
            {plural(story.sources.length, "publisher")} covering this story
            {story.articles.length > story.sources.length
              ? ` across ${plural(story.articles.length, "article")}`
              : ""}
            . Coverage is not evidence: outlets repeat each other.
          </span>
        </div>
        <div className="source-row">
          {story.sources.map((name) => (
            <SourceChip key={name} name={name} brand={brands.get(name) ?? "#6d665c"} />
          ))}
        </div>
      </div>

      <div className="article__hero">
        <Media
          src={story.image_url}
          alt={`Illustration from ${story.lead_source?.name ?? "the lead source"}`}
          brand={story.lead_source?.brand}
          name={story.lead_source?.name}
          eager
        />
      </div>
      <p className="caption">
        Image supplied by {story.lead_source?.name ?? "the publisher"} ·{" "}
        {story.image_source === "og" ? "from the article's share card" : "from the feed"}
      </p>

      <div className="article__body">
        <section aria-labelledby="coverage-title">
          <div className="section__head">
            <h2 className="section__title" id="coverage-title">
              Coverage
            </h2>
            <span className="section__note">{plural(story.articles.length, "article")} in this story</span>
          </div>
          <ul className="coverage">
            {story.articles.map((article) => (
              <li key={article.id} className="coverage__item">
                <div>
                  <span className="coverage__source">{article.source.name}</span>
                  <h3 className="coverage__title">
                    <a href={article.url} target="_blank" rel="noreferrer noopener">
                      {article.title}
                    </a>
                  </h3>
                  {article.summary && <p className="coverage__summary">{article.summary}</p>}
                  <div className="coverage__meta">
                    <span title={`Published ${article.published_at}`}>
                      Published {timeAgo(article.published_at)}
                    </span>
                    <span aria-hidden="true">·</span>
                    <span title={`First fetched by Signal ${article.fetched_at}`}>
                      seen {timeAgo(article.fetched_at)}
                    </span>
                    <span aria-hidden="true">·</span>
                    <a href={article.url} target="_blank" rel="noreferrer noopener" style={{ color: "var(--accent-ink)" }}>
                      Read at {article.source.name}
                    </a>
                  </div>
                </div>
                <div className="coverage__media">
                  <Media
                    src={article.image_url}
                    alt=""
                    brand={article.source.brand}
                    name={article.source.name}
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>

        <aside className="rail rail--sticky" aria-label="About this story">
          <section className="panel">
            <h2 className="panel__title">Why these are one story</h2>
            <p style={{ fontSize: "0.84rem", color: "var(--muted)", margin: "0 0 0.5rem" }}>
              Each headline was compared with the others by TF-IDF cosine similarity. This story's members
              average a similarity of <strong style={{ color: "var(--ink)" }}>{story.cohesion.toFixed(3)}</strong>.
            </p>
            <div className="meter" aria-hidden="true">
              <div className="meter__fill" style={{ width: `${Math.min(100, story.cohesion * 180)}%` }} />
            </div>
            <p style={{ fontSize: "0.76rem", color: "var(--muted)", margin: "0.4rem 0 0.9rem" }}>
              {percent(Math.min(1, story.cohesion))} mean pairwise similarity · merge threshold 0.14
            </p>
            {story.keyphrases.length > 0 && (
              <>
                <h3 className="panel__title" style={{ marginTop: "0.4rem" }}>
                  Shared terms
                </h3>
                <div>
                  {story.keyphrases.map((phrase) => (
                    <span className="keyphrase" key={phrase}>
                      {phrase}
                    </span>
                  ))}
                </div>
              </>
            )}
            <p style={{ fontSize: "0.8rem", marginTop: "0.75rem" }}>
              <Link to="/method" style={{ color: "var(--accent-ink)" }}>
                How clustering works →
              </Link>
            </p>
          </section>

          <section className="panel">
            <h2 className="panel__title">Outlets</h2>
            <ul className="ranked">
              {story.sources.map((name) => (
                <li key={name} style={{ gridTemplateColumns: "1fr auto" }}>
                  <span className="ranked__title">{name}</span>
                  <span className="ranked__meta" style={{ marginTop: 0 }}>
                    {story.articles.filter((article) => article.source.name === name).length}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          {story.related.length > 0 && (
            <section className="panel">
              <h2 className="panel__title">Also in {story.category}</h2>
              <ol className="ranked">
                {story.related.map((item) => (
                  <li key={item.id} style={{ gridTemplateColumns: "1fr" }}>
                    <span>
                      <Link to={`/story/${item.id}`} className="ranked__title">
                        {item.title}
                      </Link>
                      <span className="ranked__meta">{plural(item.source_count, "outlet")}</span>
                    </span>
                  </li>
                ))}
              </ol>
            </section>
          )}
        </aside>
      </div>

      {related && related.related.length > 0 && (
        <section className="related" aria-label="Related stories">
          <h2 className="section__title" style={{ fontSize: "1.05rem" }}>
            Related stories
          </h2>
          <p className="related__note">
            Ranked by shared headline terms, not by a model: {related.considered} recent stories were
            compared. The terms each match shares are shown so you can judge it.
          </p>
          <ul className="related__list">
            {related.related.map((item) => (
              <li key={item.id} className="related__item">
                <Link to={`/story/${item.id}`}>{item.title}</Link>
                <span className="related__meta">
                  {item.category} · {plural(item.source_count, "outlet")} · shares{" "}
                  {item.shared_terms.join(", ")}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
