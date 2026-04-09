// Favorites CRUD hook

import { useState, useCallback } from 'react';
import { NewsItem } from '@/types/news';
import { api } from '@/lib/api';

export function useFavorites() {
  const [favorites, setFavorites] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchFavorites = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/favorites');
      setFavorites(response.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch favorites');
    } finally {
      setLoading(false);
    }
  }, []);

  const addFavorite = useCallback(async (newsId: string) => {
    try {
      await api.post(`/favorites/${newsId}`);
      // TODO: Update local state
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add favorite');
    }
  }, []);

  const removeFavorite = useCallback(async (newsId: string) => {
    try {
      await api.delete(`/favorites/${newsId}`);
      setFavorites(favorites.filter((f) => f.id !== newsId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove favorite');
    }
  }, [favorites]);

  return {
    favorites,
    loading,
    error,
    fetchFavorites,
    addFavorite,
    removeFavorite,
  };
}
