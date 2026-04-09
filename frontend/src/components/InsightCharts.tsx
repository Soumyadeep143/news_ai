// Insight charts component

import React from 'react';

interface InsightChartsProps {
  data?: any;
}

export default function InsightCharts({ data: _data }: InsightChartsProps) {
  return (
    <div className="grid grid-cols-2 gap-4">
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="font-semibold mb-4">Articles by Source</h3>
        <div className="space-y-2">
          <div className="flex justify-between">
            <span>arXiv</span>
            <span>245</span>
          </div>
          <div className="flex justify-between">
            <span>Hacker News</span>
            <span>156</span>
          </div>
          <div className="flex justify-between">
            <span>Reddit</span>
            <span>89</span>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="font-semibold mb-4">Top Tags</h3>
        <div className="flex flex-wrap gap-2">
          {['LLM', 'NLP', 'Vision', 'ML', 'Research'].map((tag) => (
            <span key={tag} className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">
              {tag}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
