# Database Schema

## Tables

### sources
- id (INT, PK)
- name (STRING, UNIQUE)
- url (STRING, UNIQUE)
- source_type (STRING) - rss, api, scraper
- active (BOOLEAN)
- created_at, updated_at

### users
- id (INT, PK)
- name (STRING)
- email (STRING, UNIQUE, INDEX)
- hashed_password (STRING)
- role (STRING) - user, admin
- created_at, updated_at

### news_items
- id (INT, PK)
- source_id (FK → sources)
- title (STRING, INDEX)
- summary (TEXT)
- url (STRING, UNIQUE, INDEX)
- published_at (DATETIME, INDEX)
- tags (ARRAY)
- is_duplicate (BOOLEAN, INDEX)
- embedding (VECTOR)
- impact_score (INT)
- author (STRING)
- created_at, updated_at

### favorites
- id (INT, PK)
- user_id (FK → users, INDEX)
- news_item_id (FK → news_items)
- created_at

### broadcast_logs
- id (INT, PK)
- favorite_id (FK → favorites, INDEX)
- platform (STRING)
- status (STRING) - pending, sent, failed
- timestamp (DATETIME)
- error_message (STRING)

## Indexes
- news_items.title
- news_items.url
- news_items.published_at
- news_items.is_duplicate
- favorites.user_id
- broadcast_logs.favorite_id
