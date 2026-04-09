# Architecture Overview

## System Architecture

```
┌─────────────────┐
│   Frontend      │
│ (Next.js)       │
└────────┬────────┘
         │
         │ HTTP
         │
┌────────▼────────┐
│  Nginx (Proxy)  │
└────────┬────────┘
         │
    ┌────┴─────┐
    │           │
┌───▼──┐  ┌───▼──────┐
│ API  │  │ Workers  │
└───┬──┘  └───┬──────┘
    │         │
┌───▼─────────▼──┐
│  PostgreSQL    │
│  (Data Store)  │
└────────────────┘

┌────────────────┐
│   Redis        │
│   (Queue/Cache)│
└────────────────┘
```

## Data Flow

1. **Ingestion**: Fetchers → Scheduler → Celery Workers
2. **Processing**: Deduplication → Tagging → Scoring → Embeddings
3. **Storage**: PostgreSQL with pgvector support
4. **API**: FastAPI endpoints for CRUD operations
5. **Frontend**: Next.js consuming API routes

## Key Components

- **Fetchers**: 7 different data sources (RSS, arXiv, HN, Reddit, YouTube, PH, PwC)
- **Processing**: Dedup, clustering, summarization, tagging, scoring
- **Broadcast**: Email, LinkedIn, WhatsApp, Newsletter, Blog
- **AI**: LLM integration, caption generation, semantic dedup
