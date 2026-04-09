// Debounced search & filter hook

import { useState, useCallback, useEffect } from 'react';

interface SearchFilters {
  search?: string;
  source?: string;
  tag?: string;
}

export function useSearch() {
  const [filters, setFilters] = useState<SearchFilters>({});
  const [debouncedFilters, setDebouncedFilters] = useState<SearchFilters>({});

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedFilters(filters);
    }, 300);

    return () => clearTimeout(timer);
  }, [filters]);

  const updateFilter = useCallback((key: string, value: string) => {
    setFilters((prev) => ({
      ...prev,
      [key]: value || undefined,
    }));
  }, []);

  return {
    filters: debouncedFilters,
    updateFilter,
  };
}
