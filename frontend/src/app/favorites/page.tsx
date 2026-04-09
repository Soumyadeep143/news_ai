// Favorites tab

'use client';

import React from 'react';
import { useFavorites } from '@/hooks/useFavorites';
import NewsFeed from '@/components/NewsFeed';

export default function FavoritesPage() {
  const { favorites, loading, error } = useFavorites();

  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold mb-6">My Favorites</h1>
      
      {loading && <div>Loading favorites...</div>}
      {error && <div className="text-red-600">Error: {error}</div>}
      {!loading && favorites.length > 0 && <NewsFeed items={favorites} />}
      {!loading && favorites.length === 0 && (
        <div className="text-center text-gray-500">
          <p>No favorites yet. Start adding articles!</p>
        </div>
      )}
    </div>
  );
}
