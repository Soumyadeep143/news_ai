// Enhanced News card component with modern design

'use client';

import React from 'react';
import FavoriteButton from './FavoriteButton';
import { NewsItem } from '@/types/news';

interface NewsCardProps {
  item: NewsItem;
  onFavorite?: (id: string) => void;
}

export default function NewsCard({ item, onFavorite }: NewsCardProps) {
  const [showBroadcast, setShowBroadcast] = React.useState(false);

  // Get badge color based on source
  const getSourceColor = (source: string) => {
    const colors: Record<string, string> = {
      'arxiv': 'bg-purple-100 text-purple-800',
      'hacker news': 'bg-orange-100 text-orange-800',
      'reddit': 'bg-red-100 text-red-800',
      'openai': 'bg-green-100 text-green-800',
      'meta': 'bg-blue-100 text-blue-800',
    };
    const key = source.toLowerCase();
    return colors[key] || 'bg-gray-100 text-gray-800';
  };

  // Format date
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) return 'Just now';
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  // Get impact level badge
  const getImpactLevel = (score: number) => {
    if (score >= 9) return { label: '🔥 Trending', color: 'text-red-600' };
    if (score >= 8) return { label: '⭐ Hot', color: 'text-orange-600' };
    if (score >= 7) return { label: '👍 Popular', color: 'text-blue-600' };
    return { label: '📌 New', color: 'text-gray-600' };
  };

  const impact = getImpactLevel(item.impact_score || 5);

  return (
    <article className="group bg-white rounded-xl shadow-sm hover:shadow-xl transition-all duration-300 border border-gray-100 overflow-hidden">
      <div className="flex flex-col md:flex-row">
        {/* Image Section */}
        <div className="md:w-48 h-48 md:h-auto overflow-hidden bg-gradient-to-br from-blue-400 to-purple-500 flex-shrink-0">
          <img
            src="https://via.placeholder.com/400x300?text=AI+News"
            alt={item.title}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          />
        </div>

        {/* Content Section */}
        <div className="flex-1 p-6 flex flex-col justify-between">
          {/* Header with badges */}
          <div>
            <div className="flex items-start justify-between mb-3 gap-2">
              <div className="flex items-center gap-2 flex-wrap">
                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getSourceColor(item.source)}`}>
                  📰 {item.source}
                </span>
                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${impact.color} bg-opacity-10 border border-current`}>
                  {impact.label}
                </span>
              </div>
              <time className="text-xs text-gray-500 whitespace-nowrap flex-shrink-0">
                {formatDate(item.published_at)}
              </time>
            </div>

            {/* Title */}
            <h2 className="text-lg font-bold mb-2 text-gray-900 group-hover:text-blue-700 transition-colors line-clamp-2">
              <a href={item.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                {item.title}
              </a>
            </h2>

            {/* Description */}
            <p className="text-gray-600 text-sm mb-4 line-clamp-2">
              {item.summary || item.title}
            </p>

            {/* Tags */}
            <div className="flex flex-wrap gap-2 mb-4">
              {item.tags && item.tags.map((tag) => (
                <span key={tag} className="px-2.5 py-1 bg-gray-100 text-gray-700 text-xs rounded-lg hover:bg-gray-200 transition-colors cursor-pointer">
                  #{tag}
                </span>
              ))}
            </div>
          </div>

          {/* Footer with actions */}
          <div className="flex items-center justify-between pt-4 border-t border-gray-100">
            <div className="flex items-center gap-3">
              <button
                onClick={() => window.open(item.url, '_blank')}
                className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
              >
                Read More →
              </button>
              <button
                onClick={() => setShowBroadcast(!showBroadcast)}
                className="px-4 py-2 bg-gray-100 text-gray-700 text-sm font-medium rounded-lg hover:bg-gray-200 transition-colors"
              >
                Share
              </button>
            </div>
            <FavoriteButton newsId={item.id} onFavorite={onFavorite} />
          </div>

          {/* Impact Score Bar */}
          <div className="mt-3 flex items-center gap-2">
            <span className="text-xs text-gray-500 w-12">Score:</span>
            <div className="flex-1 bg-gray-200 h-2 rounded-full overflow-hidden">
              <div
                className="bg-gradient-to-r from-blue-500 to-purple-500 h-full transition-all duration-300"
                style={{ width: `${(item.impact_score || 5) * 10}%` } as React.CSSProperties}
              />
            </div>
            <span className="text-sm font-bold text-gray-700 w-10 text-right">
              {(item.impact_score || 5).toFixed(1)}/10
            </span>
          </div>
        </div>
      </div>
    </article>
  );
}
