// Fetch & sort news feed hook

import { useState, useCallback } from 'react';
import { NewsItem } from '@/types/news';
import { api } from '@/lib/api';

export function useNews() {
  const [news, setNews] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchNews = useCallback(
    async (options: { sortBy?: string; [key: string]: any } = {}) => {
      setLoading(true);
      setError(null);

      try {
        const params = new URLSearchParams();
        Object.entries(options).forEach(([key, value]) => {
          if (value) params.append(key, String(value));
        });

        const response = await api.get(`/news?${params.toString()}`);
        setNews(response.items || []);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch news');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { news, loading, error, fetchNews };
}
