// In production the API is proxied through the same origin (see vercel.json),
// so the browser reuses the document's connection and the edge can cache both
// the JSON and the resized images. Locally the dev server talks to uvicorn.
const LOCAL_API = "http://localhost:8000";

export const API_BASE = (
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ??
  (typeof window !== "undefined" && window.location.hostname === "localhost" ? LOCAL_API : "")
).replace(/\/$/, "");

/** Publisher images are served through our own resizing proxy, never hotlinked. */
/**
 * The publisher's own image URL, used as-is.
 *
 * Signal used to proxy every image through the API to resize it and re-encode it
 * as WebP. That cost the backend a decode per image, and a page load asking for
 * twenty of them at once was enough to take a 512 MB container to its limit. The
 * browser now loads the publisher's URL directly, which is what the image is
 * anyway; `Media` falls back to a tile naming the publisher when one refuses to
 * load.
 */
export function imageUrl(src: string | null | undefined): string {
  return src ?? "";
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}) },
    ...init,
  });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      /* keep the status text */
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export const api = {
  stories: (params: {
    category?: string;
    q?: string;
    sort?: "latest" | "coverage" | "relevance";
    min_sources?: number;
    limit?: number;
    offset?: number;
    lean?: boolean;
    source?: string;
    since?: string;
    until?: string;
  }) => {
    const query = new URLSearchParams();
    if (params.category && params.category !== "all") query.set("category", params.category);
    if (params.q) query.set("q", params.q);
    if (params.sort) query.set("sort", params.sort);
    if (params.min_sources) query.set("min_sources", String(params.min_sources));
    if (params.source) query.set("source", params.source);
    if (params.since) query.set("since", params.since);
    if (params.until) query.set("until", params.until);
    if (params.lean) query.set("lean", "true");
    query.set("limit", String(params.limit ?? 24));
    query.set("offset", String(params.offset ?? 0));
    return request<import("./types").StoryList>(`/api/stories?${query.toString()}`);
  },
  story: (id: string) => request<import("./types").StoryDetail>(`/api/stories/${id}`),
  related: (id: string, limit = 6) =>
    request<import("./types").RelatedResponse>(`/api/stories/${id}/related?limit=${limit}`),
  digest: (period: "daily" | "weekly") =>
    request<import("./types").Digest>(`/api/digest?period=${period}`),
  stats: () => request<import("./types").Stats>("/api/stats"),
  categories: () =>
    request<{ categories: import("./types").CategoryStat[]; total_stories: number }>("/api/categories"),
  sources: () =>
    request<{
      count: number;
      sources: import("./types").FeedSource[];
      relevance_filter: { ai_native_sources: string[]; pattern_count: number };
    }>("/api/sources"),
  method: () => request<import("./types").MethodInfo>("/api/method"),
  evaluation: () => request<import("./types").EvalResult>("/api/eval/clustering"),
  similarity: (payload: { a_title: string; a_summary: string; b_title: string; b_summary: string }) =>
    request<import("./types").SimilarityResult>("/api/eval/similarity", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  status: () =>
    request<{
      ingest: { running: boolean; last_error: string | null; last_finished: string | null };
      runs: {
        id: number;
        started_at: string;
        finished_at: string | null;
        status: string;
        articles_new: number;
        clusters: number;
      }[];
      refresh_minutes: number;
    }>("/api/status"),
  refresh: () =>
    request<{ status: string }>("/api/refresh", { method: "POST" }).catch((error: ApiError) => {
      if (error.status === 409) return { status: "busy" };
      throw error;
    }),
};
