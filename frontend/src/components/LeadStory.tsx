import { Link } from "react-router-dom";
import type { Story } from "../types";
import { plural, splitAttribution, timeAgo } from "../lib/format";
import { Media } from "./Media";
import { SourceChip } from "./SourceChip";

export function LeadStory({ story }: { story: Story }) {
  const brands = new Map<string, string>();
  const leadTitle = splitAttribution(story.title);
  for (const article of story.articles) {
    brands.set(article.source.name, article.source.brand);
  }
  for (const ref of story.source_refs ?? []) {
    brands.set(ref.name, ref.brand);
  }
  const names = story.sources.slice(0, 6);
  return (
    <section className="lead" aria-labelledby="lead-title">
      <Link to={`/story/${story.id}`} tabIndex={-1} aria-hidden="true">
        <div className="lead__media">
          <Media
            src={story.image_url}
            alt=""
            brand={story.lead_source?.brand}
            name={story.lead_source?.name}
            eager
            priority
            sizes="(min-width: 900px) 55vw, 100vw"
            widths={[640, 800, 1280]}
          />
        </div>
      </Link>
      <div>
        <span className="kicker">
          Lead story
          <span className="dot" aria-hidden="true" />
          {story.category}
          <span className="dot" aria-hidden="true" />
          {plural(story.source_count, "outlet")}
        </span>
        <h2 className="lead__title" id="lead-title">
          <Link to={`/story/${story.id}`}>
            {leadTitle.main}
            {leadTitle.attribution && (
              <>
                {" "}
                <span className="title-attrib">{leadTitle.attribution}</span>
              </>
            )}
          </Link>
        </h2>
        {story.summary && <p className="lead__dek">{story.summary}</p>}
        <div className="meta">
          <span>
            Updated <strong>{timeAgo(story.last_published)}</strong>
          </span>
          <span className="dot" aria-hidden="true" />
          <span>{plural(story.article_count, "article")} merged into one story</span>
        </div>
        <div className="source-row" aria-label="Outlets covering this story">
          {names.map((name) => (
            <SourceChip key={name} name={name} brand={brands.get(name) ?? "#6d665c"} />
          ))}
          {story.sources.length > names.length && (
            <span className="source-chip">+{story.sources.length - names.length} more</span>
          )}
        </div>
      </div>
    </section>
  );
}
