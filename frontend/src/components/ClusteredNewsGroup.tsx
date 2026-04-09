// Clustered articles component

import React from 'react';
import NewsCard from './NewsCard';
import { NewsItem } from '@/types/news';

interface ClusteredNewsGroupProps {
  title: string;
  items: NewsItem[];
}

export default function ClusteredNewsGroup({ title, items }: ClusteredNewsGroupProps) {
  const [expanded, setExpanded] = React.useState(false);

  return (
    <div className="border rounded-lg p-4 mb-4">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-2 text-lg font-semibold"
      >
        <span>{expanded ? '▼' : '▶'}</span>
        {title} ({items.length})
      </button>

      {expanded && (
        <div className="mt-4 space-y-4">
          {items.map((item) => (
            <NewsCard key={item.id} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
