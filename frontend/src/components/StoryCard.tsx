import { Link } from "react-router-dom";
import { SaveButton } from "./SaveButton";
import type { Story } from "../types";
import { plural, timeAgo, splitAttribution } from "../lib/format";
import { Media } from "./Media";

export function StoryCard({ story, eager }: { story: Story; eager?: boolean }) {
  const cardTitle = splitAttribution(story.title);
  return (
    <article className="card">
      <Link to={`/story/${story.id}`} aria-label={story.title}>
        <div className="card__media">
          <Media
            src={story.image_url}
            alt=""
            brand={story.lead_source?.brand}
            name={story.lead_source?.name}
            eager={eager}
            sizes="(min-width: 1080px) 30vw, (min-width: 640px) 50vw, 100vw"
            widths={[480, 800]}
          />
        </div>
      </Link>
      <span className="kicker">
        {story.category}
        <span className="dot" aria-hidden="true" />
        {plural(story.source_count, "source")}
      </span>
      <h3 className="card__title">
        <Link to={`/story/${story.id}`}>
          {cardTitle.main}
          {cardTitle.attribution && (
            <>
              {" "}
              <span className="title-attrib">{cardTitle.attribution}</span>
            </>
          )}
        </Link>
      </h3>
      {story.summary && <p className="card__dek">{story.summary}</p>}
      <div className="meta">
        <span title={`Published ${story.last_published}`}>Published {timeAgo(story.last_published)}</span>
        <SaveButton compact story={story} />
        <span className="dot" aria-hidden="true" />
        <span>{plural(story.article_count, "article")}</span>
      </div>
    </article>
  );
}
