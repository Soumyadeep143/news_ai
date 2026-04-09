// News feed list component - Enhanced

'use client';

import React from 'react';
import NewsCard from './NewsCard';
import { NewsItem } from '@/types/news';

interface NewsFeedProps {
  items: NewsItem[];
  onFavorite?: (id: string) => void;
}

export default function NewsFeed({ items, onFavorite }: NewsFeedProps) {
  return (
    <div className="space-y-6">
      {items.map((item, index) => (
        <div
          key={item.id}
          className="animate-fade-in"
          style={{ animationDelay: `${index * 0.1}s` } as React.CSSProperties}
        >
          <NewsCard
            item={item}
            onFavorite={onFavorite}
          />
        </div>
      ))}
    </div>
  );
}
