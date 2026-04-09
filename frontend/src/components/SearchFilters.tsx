// Search and filter component - Enhanced

'use client';

import React, { useState } from 'react';

interface SearchFiltersProps {
  onFilterChange: (filters: any) => void;
}

export default function SearchFilters({ onFilterChange }: SearchFiltersProps) {
  const [search, setSearch] = useState('');
  const [source, setSource] = useState('');
  const [tag, setTag] = useState('');

  const handleChange = () => {
    onFilterChange({
      search: search || undefined,
      source: source || undefined,
      tag: tag || undefined,
    });
  };

  React.useEffect(() => {
    handleChange();
  }, [search, source, tag]);

  // Available options
  const sources = [
    { value: 'arxiv', label: '📚 arXiv' },
    { value: 'hacker news', label: '🔗 Hacker News' },
    { value: 'reddit', label: '🤖 Reddit' },
    { value: 'openai', label: '🟢 OpenAI Blog' },
    { value: 'meta', label: '💙 Meta' }
  ];

  const tags = [
    { value: 'llm', label: 'LLM' },
    { value: 'ai', label: 'AI' },
    { value: 'ml', label: 'Machine Learning' },
    { value: 'nlp', label: 'NLP' },
    { value: 'research', label: 'Research' },
    { value: 'open-source', label: 'Open Source' },
    { value: 'safety', label: 'Safety' },
    { value: 'fine-tuning', label: 'Fine-tuning' }
  ];

  return (
    <div className="space-y-6">
      {/* Search Input */}
      <div>
        <label className="block text-sm font-semibold mb-3 text-gray-900">🔎 Search</label>
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search articles by title or content..."
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all placeholder:text-gray-400"
        />
      </div>

      {/* Source Filter */}
      <div>
        <label htmlFor="source-select" className="block text-sm font-semibold mb-3 text-gray-900">📰 Source</label>
        <select
          id="source-select"
          aria-label="Filter by source"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all bg-white cursor-pointer"
        >
          <option value="">All Sources</option>
          {sources.map(s => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </select>
      </div>

      {/* Tag Filter */}
      <div>
        <label htmlFor="tag-select" className="block text-sm font-semibold mb-3 text-gray-900">#️⃣ Topics</label>
        <select
          id="tag-select"
          aria-label="Filter by topic"
          value={tag}
          onChange={(e) => setTag(e.target.value)}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all bg-white cursor-pointer"
        >
          <option value="">All Topics</option>
          {tags.map(t => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </select>
      </div>

      {/* Selected Filters Display */}
      {(search || source || tag) && (
        <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
          <p className="text-xs font-semibold text-blue-900 mb-2">Active Filters:</p>
          <div className="flex flex-wrap gap-2">
            {search && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                Search: {search}
                <button onClick={() => setSearch('')} className="ml-1 hover:text-blue-600">✕</button>
              </span>
            )}
            {source && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                Source: {source}
                <button onClick={() => setSource('')} className="ml-1 hover:text-green-600">✕</button>
              </span>
            )}
            {tag && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                Topic: {tag}
                <button onClick={() => setTag('')} className="ml-1 hover:text-purple-600">✕</button>
              </span>
            )}
          </div>
        </div>
      )}

      {/* Clear All Button */}
      {(search || source || tag) && (
        <button
          onClick={() => {
            setSearch('');
            setSource('');
            setTag('');
          }}
          className="w-full px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
        >
          ✨ Clear All Filters
        </button>
      )}
    </div>
  );
}
