export type SourceRef = {
  id: string;
  name: string;
  brand: string;
  homepage: string;
};

export type Article = {
  id: string;
  title: string;
  summary: string;
  url: string;
  author: string | null;
  published_at: string;
  fetched_at: string;
  image_url: string | null;
  image_source: string;
  source: SourceRef;
};

export type Story = {
  id: string;
  title: string;
  summary: string;
  category: string;
  image_url: string | null;
  image_source: string;
  article_count: number;
  source_count: number;
  first_published: string;
  last_published: string;
  first_fetched?: string | null;
  last_fetched?: string | null;
  keyphrases: string[];
  cohesion: number;
  lead_source: SourceRef | null;
  sources: string[];
  source_refs?: { name: string; brand: string }[];
  articles: Article[];
};

export type StoryList = {
  total: number;
  limit: number;
  offset: number;
  query: string;
  category: string;
  sort: string;
  stories: Story[];
};

export type StoryDetail = Story & {
  related: {
    id: string;
    title: string;
    category: string;
    source_count: number;
    last_published: string;
    image_url: string | null;
  }[];
};

export type CategoryStat = { name: string; stories: number; source_links: number };

export type Stats = {
  articles: number;
  stories: number;
  multi_source_stories: number;
  largest_story_sources: number;
  stories_with_image: number;
  articles_with_image: number;
  image_coverage: number;
  sources: { id: string; name: string; articles: number }[];
  top_stories: {
    id: string;
    title: string;
    source_count: number;
    article_count: number;
    category: string;
  }[];
  feed_health: {
    ok: number;
    failed: number;
    newest_fetch: string | null;
    oldest_fetch: string | null;
    backing_off: number;
  };
  window: { first_published: string | null; last_published: string | null };
  last_run: {
    id: number;
    started_at: string;
    finished_at: string | null;
    status: string;
    feeds_ok: number;
    feeds_failed: number;
    articles_new: number;
    clusters: number;
    images_found: number;
  } | null;
};

export type FeedSource = {
  id: string;
  name: string;
  homepage: string;
  feed_url: string;
  category: string;
  brand: string;
  articles: number;
  last_fetch_at: string | null;
  last_status: string;
  last_error: string | null;
  http_status: number | null;
  items_seen: number;
  fail_streak: number;
  attempts: number;
};

export type MethodInfo = {
  threshold: number;
  time_window_hours: number;
  window_days: number;
  title_weighting: string;
  candidate_generation: string;
  feeds: number;
  relevance_patterns: number;
  corpus_articles: number;
  refresh_minutes: number;
  labelled_pairs: number;
  source_code: string;
};

export type EvalPair = {
  a: string;
  b: string;
  a_source: string;
  b_source: string;
  same_story: boolean;
  similarity: number;
  predicted_same: boolean;
  correct: boolean;
};

export type EvalResult = {
  available: boolean;
  threshold: number;
  pairs: number;
  positives: number;
  negatives: number;
  true_positive: number;
  false_positive: number;
  true_negative: number;
  false_negative: number;
  precision: number;
  recall: number;
  f1: number;
  accuracy: number;
  corpus_articles: number;
  results: EvalPair[];
};

export type SimilarityResult = {
  similarity: number;
  threshold: number;
  same_story: boolean;
  shared_terms: { term: string; idf: number }[];
};

export type RelatedStory = {
  id: string;
  title: string;
  category: string;
  last_published: string;
  source_count: number;
  score: number;
  shared_terms: string[];
  shared_names: string[];
  shared_phrases: string[];
  reason: string;
};

export type RelatedResponse = {
  story_id: string;
  considered: number;
  method: string;
  related: RelatedStory[];
};

export type DigestStory = {
  id: string;
  title: string;
  last_published: string;
  source_count: number;
  sources: string[];
};

export type DigestSection = {
  category: string;
  stories_in_window: number;
  stories: DigestStory[];
};

export type Digest = {
  period: "daily" | "weekly";
  window_start: string;
  generated_at: string;
  window_rule: string;
  stories_in_window: number;
  considered: number;
  sections: DigestSection[];
};
