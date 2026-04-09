// Favorite button component

import React, { useState } from 'react';

interface FavoriteButtonProps {
  newsId: string;
  onFavorite?: (id: string) => void;
}

export default function FavoriteButton({ newsId, onFavorite }: FavoriteButtonProps) {
  const [isFavorite, setIsFavorite] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    try {
      if (isFavorite) {
        // Remove from favorites
        await fetch(`/api/proxy/favorites/${newsId}`, { method: 'DELETE' });
      } else {
        // Add to favorites
        await fetch(`/api/proxy/favorites/${newsId}`, { method: 'POST' });
      }
      setIsFavorite(!isFavorite);
      onFavorite?.(newsId);
    } catch (error) {
      console.error('Error updating favorite:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handleClick}
      disabled={loading}
      className={`px-4 py-2 rounded transition ${
        isFavorite
          ? 'bg-yellow-400 text-white hover:bg-yellow-500'
          : 'bg-gray-200 text-gray-800 hover:bg-gray-300'
      }`}
    >
      {loading ? '...' : isFavorite ? '⭐ Favorited' : '☆ Favorite'}
    </button>
  );
}
