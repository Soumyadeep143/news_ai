// Admin panel

'use client';

import React, { useState } from 'react';
import AdminSourceManager from '@/components/AdminSourceManager';
import RefreshButton from '@/components/RefreshButton';

export default function AdminPage() {
  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = async () => {
    setRefreshing(true);
    // TODO: Implement refresh logic
    setTimeout(() => setRefreshing(false), 2000);
  };

  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold mb-6">Admin Panel</h1>

      <div className="mb-8">
        <RefreshButton onClick={handleRefresh} loading={refreshing} />
      </div>

      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-4">Manage Sources</h2>
        <AdminSourceManager />
      </div>
    </div>
  );
}
