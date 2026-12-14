import { useEffect, useState } from "react";
import { isSaved, saveStory, unsaveStory } from "../lib/library";

type Props = {
  story: { id: string; title: string; category: string; last_published: string };
  compact?: boolean;
};

/**
 * Save a story in this browser. No account, no request: the label says so.
 */
export function SaveButton({ story, compact = false }: Props) {
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setSaved(isSaved(story.id));
  }, [story.id]);

  const toggle = () => {
    if (saved) {
      unsaveStory(story.id);
      setSaved(false);
    } else {
      saveStory(story);
      setSaved(true);
    }
  };

  return (
    <button
      type="button"
      className={compact ? "save-button save-button--compact" : "save-button"}
      aria-pressed={saved}
      onClick={(event) => {
        event.preventDefault();
        event.stopPropagation();
        toggle();
      }}
      title={saved ? "Saved in this browser" : "Save this story in this browser"}
    >
      <span aria-hidden="true">{saved ? "★" : "☆"}</span>
      <span>{saved ? "Saved" : "Save"}</span>
    </button>
  );
}
