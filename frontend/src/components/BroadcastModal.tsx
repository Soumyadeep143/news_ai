// Broadcast modal component

import React, { useState } from 'react';
import { NewsItem } from '@/types/news';

interface BroadcastModalProps {
  item: NewsItem;
  onClose: () => void;
}

export default function BroadcastModal({ item, onClose }: BroadcastModalProps) {
  const [platform, setPlatform] = useState<'email' | 'linkedin' | 'whatsapp' | 'newsletter' | 'blog'>('email');
  const [recipient, setRecipient] = useState('');
  const [loading, setLoading] = useState(false);

  const handleBroadcast = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/proxy/broadcast/' + platform, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          news_ids: [item.id],
          platform,
          recipient: platform === 'email' ? recipient : undefined,
        }),
      });

      if (response.ok) {
        alert(`Shared to ${platform}!`);
        onClose();
      }
    } catch (error) {
      console.error('Broadcast error:', error);
      alert('Error broadcasting article');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center">
      <div className="bg-white rounded-lg p-6 max-w-md w-full">
        <h3 className="text-lg font-semibold mb-4">Share Article</h3>

        <div className="mb-4">
          <label htmlFor="platform-select" className="block text-sm font-medium mb-2">Platform:</label>
          <select
            id="platform-select"
            aria-label="Select broadcast platform"
            value={platform}
            onChange={(e) => setPlatform(e.target.value as "email" | "linkedin" | "whatsapp" | "newsletter" | "blog")}
            className="w-full border rounded px-3 py-2"
          >
            <option value="email">Email</option>
            <option value="linkedin">LinkedIn</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="newsletter">Newsletter</option>
            <option value="blog">Blog</option>
          </select>
        </div>

        {platform === 'email' && (
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">Email:</label>
            <input
              type="email"
              value={recipient}
              onChange={(e) => setRecipient(e.target.value)}
              className="w-full border rounded px-3 py-2"
              placeholder="your@email.com"
            />
          </div>
        )}

        <div className="flex gap-3">
          <button
            onClick={handleBroadcast}
            disabled={loading}
            className="flex-1 bg-blue-500 text-white rounded py-2 hover:bg-blue-600 disabled:opacity-50"
          >
            {loading ? 'Sharing...' : 'Share'}
          </button>
          <button
            onClick={onClose}
            className="flex-1 bg-gray-300 text-gray-800 rounded py-2 hover:bg-gray-400"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
