// Main news feed page - Enhanced UI

'use client';

import React, { useState, useEffect } from 'react';
import NewsFeed from '@/components/NewsFeed';
import SearchFilters from '@/components/SearchFilters';
import { useNews } from '@/hooks/useNews';

export default function DashboardPage() {
  const { news, loading, error, fetchNews } = useNews();
  const [sortBy, setSortBy] = useState<'date' | 'impact' | 'source'>('date');
  const [filters, setFilters] = useState({});

  useEffect(() => {
    fetchNews({ sortBy, ...filters });
  }, [sortBy, filters]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Modern Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">📰 AI News Dashboard</h1>
              <p className="text-gray-600 mt-1">Curated AI & ML News from Around the World</p>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-blue-600">{news.length}</div>
              <p className="text-sm text-gray-600">articles found</p>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="flex gap-8">
          {/* Sidebar - Filters */}
          <aside className="w-72 flex-shrink-0">
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 sticky top-24">
              <h2 className="text-lg font-bold mb-6 text-gray-900">🔍 Filters & Sort</h2>
              
              {/* Search and Filters Component */}
              <SearchFilters onFilterChange={setFilters} />
              
              {/* Sort Section */}
              <div className="mt-8 pt-8 border-t border-gray-200">
                <h3 className="font-semibold mb-4 text-gray-900 text-sm uppercase tracking-wide">Sort By</h3>
                <div className="space-y-3">
                  {[
                    { value: 'date', label: '📅 Most Recent', icon: '📅' },
                    { value: 'impact', label: '⚡ Impact Score', icon: '⚡' },
                    { value: 'source', label: '📌 By Source', icon: '📌' }
                  ].map((option) => (
                    <label key={option.value} className="flex items-center cursor-pointer p-3 rounded-lg hover:bg-gray-50 transition-colors">
                      <input
                        type="radio"
                        value={option.value}
                        checked={sortBy === option.value}
                        onChange={(e) => setSortBy(e.target.value as "date" | "source" | "impact")}
                        className="w-4 h-4 accent-blue-600"
                      />
                      <span className="ml-3 text-gray-700 font-medium">{option.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              {/* Info Box */}
              <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <p className="text-sm text-blue-900">
                  💡 <strong>Tip:</strong> Use filters to find news about specific topics, sources, or tags
                </p>
              </div>
            </div>
          </aside>

          {/* Main Content */}
          <main className="flex-1 min-w-0">
            {/* Loading State */}
            {loading && (
              <div className="flex items-center justify-center py-16">
                <div className="text-center">
                  <div className="inline-block w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mb-4"></div>
                  <p className="text-gray-600 font-medium">Loading news...</p>
                </div>
              </div>
            )}

            {/* Error State */}
            {error && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-red-900">
                <p className="font-semibold mb-2">❌ Error Loading News</p>
                <p className="text-sm">{error}</p>
              </div>
            )}

            {/* News Feed */}
            {!loading && news.length > 0 && (
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <p className="text-sm text-gray-600">
                    Showing <span className="font-bold text-gray-900">{news.length}</span> articles
                  </p>
                </div>
                <NewsFeed items={news} />
              </div>
            )}

            {/* Empty State */}
            {!loading && news.length === 0 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-16 text-center">
                <div className="text-5xl mb-4">🔍</div>
                <h3 className="text-2xl font-bold text-gray-900 mb-2">No articles found</h3>
                <p className="text-gray-600 mb-6">
                  Try adjusting your filters or search terms to find what you're looking for
                </p>
                <button
                  onClick={() => {
                    setFilters({});
                    setSortBy('date');
                  }}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
                >
                  Reset Filters
                </button>
              </div>
            )}
          </main>
        </div>
      </div>
    </div>
  );
}
