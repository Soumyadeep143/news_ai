// Broadcast mutation hook

import { useState, useCallback } from 'react';
import { api } from '@/lib/api';

interface BroadcastOptions {
  news_ids: string[];
  platform: string;
  recipient?: string;
}

export function useBroadcast() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);

  const broadcast = useCallback(
    async (options: BroadcastOptions) => {
      setLoading(true);
      setError(null);

      try {
        const response = await api.post(`/broadcast/${options.platform}`, options);
        setStatus('sent');
        return response;
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : 'Broadcast failed';
        setError(errorMsg);
        setStatus('failed');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { broadcast, loading, error, status };
}
