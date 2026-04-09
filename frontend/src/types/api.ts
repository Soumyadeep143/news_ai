// API request/response types

export interface APIResponse<T = any> {
  data?: T;
  items?: T[];
  status?: string;
  message?: string;
  error?: string;
  total?: number;
  limit?: number;
  offset?: number;
}

export interface FetchOptions {
  sortBy?: 'date' | 'impact' | 'source';
  source?: string;
  tag?: string;
  search?: string;
  limit?: number;
  offset?: number;
}
