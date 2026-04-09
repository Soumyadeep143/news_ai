// Source badge component

import React from 'react';

interface SourceBadgeProps {
  name: string;
  type?: 'source' | 'entity';
}

export default function SourceBadge({ name, type: _type = 'source' }: SourceBadgeProps) {
  const colorMap: Record<string, string> = {
    arxiv: 'bg-purple-100 text-purple-800',
    'hacker news': 'bg-orange-100 text-orange-800',
    reddit: 'bg-red-100 text-red-800',
    youtube: 'bg-red-100 text-red-800',
    'product hunt': 'bg-pink-100 text-pink-800',
  };

  const color = colorMap[name.toLowerCase()] || 'bg-gray-100 text-gray-800';

  return (
    <span className={`px-2 py-1 rounded-full text-xs font-medium ${color}`}>
      {name}
    </span>
  );
}
