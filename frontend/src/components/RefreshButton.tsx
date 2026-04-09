// Refresh button component

import React from 'react';

interface RefreshButtonProps {
  onClick: () => void;
  loading?: boolean;
}

export default function RefreshButton({ onClick, loading }: RefreshButtonProps) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className={`px-4 py-2 rounded transition ${
        loading
          ? 'bg-gray-400 text-white cursor-not-allowed'
          : 'bg-blue-500 text-white hover:bg-blue-600'
      }`}
    >
      {loading ? '🔄 Refreshing...' : '🔄 Refresh News'}
    </button>
  );
}
