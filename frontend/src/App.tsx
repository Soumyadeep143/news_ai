import { useEffect, useState } from "react";
import { Route, Routes, useLocation, useSearchParams } from "react-router-dom";
import { Masthead } from "./components/Masthead";
import { Footer } from "./components/Footer";
import { Home } from "./pages/Home";
import { StoryPage } from "./pages/StoryPage";
import { MethodPage } from "./pages/MethodPage";
import { DigestPage } from "./pages/DigestPage";
import { SavedPage } from "./pages/SavedPage";
import { api } from "./api";
import type { CategoryStat } from "./types";

function NotFound() {
  return (
    <div className="shell section">
      <h1 className="article__title">That page does not exist</h1>
      <p style={{ color: "var(--muted)" }}>Signal has a front page, story pages and a method page.</p>
      <p>
        <a href="/" style={{ color: "var(--accent-ink)" }}>
          ← Back to the front page
        </a>
      </p>
    </div>
  );
}

export default function App() {
  const [categories, setCategories] = useState<CategoryStat[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [newestStory, setNewestStory] = useState<string | null>(null);
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const query = params.get("q") ?? "";

  useEffect(() => {
    void api.categories().then((result) => setCategories(result.categories)).catch(() => setCategories([]));
  }, [location.pathname]);

  useEffect(() => {
    void api
      .stats()
      .then((stats) => {
        setLastUpdated(stats.last_run?.finished_at ?? null);
        setNewestStory(stats.window?.last_published ?? null);
      })
      .catch(() => setLastUpdated(null));
  }, []);

  // The search box lives in the masthead, so the query travels in the URL and
  // Home reads it back. One piece of state for the header and the feed.
  const setSearch = (value: string) => {
    const next = new URLSearchParams(params);
    if (value.trim()) next.set("q", value);
    else next.delete("q");
    setParams(next, { replace: true });
  };

  const refresh = async () => {
    setRefreshing(true);
    try {
      await api.refresh();
      for (let attempt = 0; attempt < 40; attempt += 1) {
        await new Promise((resolve) => setTimeout(resolve, 3000));
        const status = await api.status();
        if (!status.ingest.running) {
          setLastUpdated(status.ingest.last_finished);
          break;
        }
      }
      window.location.reload();
    } catch {
      setRefreshing(false);
    }
  };

  return (
    <>
      <Masthead
        categories={categories}
        query={query}
        onQuery={setSearch}
        onRefresh={() => void refresh()}
        refreshing={refreshing}
        lastUpdated={lastUpdated}
        newestStory={newestStory}
      />
      <main id="main">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/story/:id" element={<StoryPage />} />
          <Route path="/method" element={<MethodPage />} />
          <Route path="/digest" element={<DigestPage />} />
          <Route path="/saved" element={<SavedPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <Footer sourceCount={31} />
    </>
  );
}
