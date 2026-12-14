import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  clearHistory,
  followedTopics,
  history,
  savedStories,
  toggleFollow,
  type ReadStory,
  type SavedStory,
} from "../lib/library";
import { timeAgo } from "../lib/format";

type Tab = "saved" | "history" | "following";

/**
 * Saved stories, reading history and followed topics, all kept in this browser.
 *
 * The page states that plainly, because a reader who saves something and then opens
 * the site on a phone deserves to know why it is not there.
 */
export function SavedPage() {
  const [tab, setTab] = useState<Tab>("saved");
  const [saved, setSaved] = useState<SavedStory[]>([]);
  const [read, setRead] = useState<ReadStory[]>([]);
  const [topics, setTopics] = useState<string[]>([]);

  useEffect(() => {
    setSaved(savedStories());
    setRead(history());
    setTopics(followedTopics());
  }, [tab]);

  const empty = {
    saved: {
      title: "Nothing saved yet",
      body: "The ☆ on any story keeps it here. Saved stories stay in this browser and are not sent anywhere.",
    },
    history: {
      title: "No reading history yet",
      body: "Opening a story adds it here, newest first, so you can find your way back. It is kept on this device only.",
    },
    following: {
      title: "No topics followed yet",
      body: "Follow a topic from any story page and it appears here, with a shortcut to its latest stories.",
    },
  } as const;

  return (
    <div className="shell section">
      <span className="kicker">Your reading</span>
      <h1 className="page__title">Saved, read, followed</h1>
      <p className="page__lede">
        All three are stored in this browser only. Signal has no accounts and keeps no profile of what you
        read; clearing your site data clears this list, and another device starts empty.
      </p>

      <div className="segmented" role="group" aria-label="Reading lists" style={{ margin: "1rem 0 1.6rem" }}>
        <button type="button" aria-pressed={tab === "saved"} onClick={() => setTab("saved")}>
          Saved {saved.length > 0 ? `· ${saved.length}` : ""}
        </button>
        <button type="button" aria-pressed={tab === "history"} onClick={() => setTab("history")}>
          History {read.length > 0 ? `· ${read.length}` : ""}
        </button>
        <button type="button" aria-pressed={tab === "following"} onClick={() => setTab("following")}>
          Following {topics.length > 0 ? `· ${topics.length}` : ""}
        </button>
      </div>

      {tab === "saved" &&
        (saved.length === 0 ? (
          <div className="empty">
            <h3>{empty.saved.title}</h3>
            <p>{empty.saved.body}</p>
          </div>
        ) : (
          <ul className="digest__list">
            {saved.map((story) => (
              <li key={story.id}>
                <Link to={`/story/${story.id}`}>{story.title}</Link>
                <span className="related__meta">
                  {story.category} · saved {timeAgo(story.saved_at)} · published {timeAgo(story.last_published)}
                </span>
              </li>
            ))}
          </ul>
        ))}

      {tab === "history" &&
        (read.length === 0 ? (
          <div className="empty">
            <h3>{empty.history.title}</h3>
            <p>{empty.history.body}</p>
          </div>
        ) : (
          <>
            <ul className="digest__list">
              {read.map((story) => (
                <li key={`${story.id}-${story.read_at}`}>
                  <Link to={`/story/${story.id}`}>{story.title}</Link>
                  <span className="related__meta">
                    {story.category} · read {timeAgo(story.read_at)}
                  </span>
                </li>
              ))}
            </ul>
            <button
              type="button"
              className="chip"
              style={{ marginTop: "1.4rem" }}
              onClick={() => {
                clearHistory();
                setRead([]);
              }}
            >
              Clear reading history
            </button>
          </>
        ))}

      {tab === "following" &&
        (topics.length === 0 ? (
          <div className="empty">
            <h3>{empty.following.title}</h3>
            <p>{empty.following.body}</p>
          </div>
        ) : (
          <ul className="digest__list">
            {topics.map((topic) => (
              <li key={topic}>
                <Link to={`/?category=${encodeURIComponent(topic)}`}>{topic}</Link>
                <span className="related__meta">
                  <button
                    type="button"
                    className="chip"
                    onClick={() => {
                      toggleFollow(topic);
                      setTopics(followedTopics());
                    }}
                  >
                    Unfollow
                  </button>
                </span>
              </li>
            ))}
          </ul>
        ))}
    </div>
  );
}
