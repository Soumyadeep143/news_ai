// Main news feed component

import React from 'react';

export const metadata = {
  title: 'AI News Dashboard',
  description: 'Curated AI news aggregation',
};

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col h-screen">
      <header className="bg-white border-b p-4">
        <h1 className="text-2xl font-bold">AI News Dashboard</h1>
      </header>
      <main className="flex-1 overflow-auto">
        {children}
      </main>
    </div>
  );
}
