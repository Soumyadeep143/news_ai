// Admin source manager component

import React, { useState } from 'react';

interface Source {
  id: string;
  name: string;
  url: string;
  active: boolean;
}

export default function AdminSourceManager() {
  const [sources, setSources] = useState<Source[]>([
    { id: '1', name: 'arXiv', url: 'https://arxiv.org', active: true },
    { id: '2', name: 'Hacker News', url: 'https://news.ycombinator.com', active: true },
  ]);
  const [newSource, setNewSource] = useState({ name: '', url: '' });

  const handleAdd = () => {
    if (newSource.name && newSource.url) {
      setSources([
        ...sources,
        { id: Date.now().toString(), ...newSource, active: true },
      ]);
      setNewSource({ name: '', url: '' });
    }
  };

  const toggleSource = (id: string) => {
    setSources(sources.map((s) => (s.id === id ? { ...s, active: !s.active } : s)));
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <input
          type="text"
          placeholder="Source name"
          value={newSource.name}
          onChange={(e) => setNewSource({ ...newSource, name: e.target.value })}
          className="border rounded px-3 py-2"
        />
        <div className="flex gap-2">
          <input
            type="text"
            placeholder="URL"
            value={newSource.url}
            onChange={(e) => setNewSource({ ...newSource, url: e.target.value })}
            className="flex-1 border rounded px-3 py-2"
          />
          <button
            onClick={handleAdd}
            className="bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600"
          >
            Add
          </button>
        </div>
      </div>

      <div className="space-y-2">
        {sources.map((source) => (
          <div
            key={source.id}
            className="flex items-center justify-between bg-gray-50 p-3 rounded"
          >
            <div>
              <h4 className="font-medium">{source.name}</h4>
              <p className="text-sm text-gray-600">{source.url}</p>
            </div>
            <button
              onClick={() => toggleSource(source.id)}
              className={`px-3 py-1 rounded ${
                source.active ? 'bg-green-200 text-green-800' : 'bg-gray-200 text-gray-800'
              }`}
            >
              {source.active ? 'Active' : 'Inactive'}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
