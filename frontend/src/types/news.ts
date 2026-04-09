// TypeScript types for news data

export interface NewsItem {
  id: string;
  source_id?: string;
  title: string;
  summary?: string;
  description?: string;
  url: string;
  published_at: string;
  source: string;
  author?: string;
  tags?: string[];
  impact_score?: number;
  image_url?: string;
  embedding?: number[];
  is_duplicate?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface Source {
  id: string;
  name: string;
  url: string;
  source_type: string;
  active: boolean;
}

export interface Favorite {
  id: string;
  user_id: string;
  news_item_id: string;
  created_at: string;
}

export interface BroadcastLog {
  id: string;
  favorite_id: string;
  platform: string;
  status: 'pending' | 'sent' | 'failed';
  timestamp: string;
  error_message?: string;
}
