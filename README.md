# AI News Dashboard

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Node.js Version](https://img.shields.io/badge/node.js-18+-green.svg)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-black?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-black?logo=next.js)](https://nextjs.org/)
[![Docker](https://img.shields.io/badge/Docker-blue?logo=docker)](https://www.docker.com/)

Curated AI news aggregation platform with real-time ingestion from 20+ sources, intelligent processing, and multi-channel broadcasting.

## ✨ Showcase

Here's a glimpse of the AI News Dashboard in action!

![AI News Dashboard Animation](./images/Screenshot 2026-04-09 145354.jpg)

## 📋 Features

- **News Ingestion**: Automatically fetches from RSS feeds, arXiv, Hacker News, Reddit, YouTube, Product Hunt, Papers with Code
- **Processing**: Deduplication (≥0.9 precision), clustering, summarization, tagging, impact scoring
- **Database**: PostgreSQL with pgvector for semantic search and embeddings
- **Broadcasting**: Email, LinkedIn, WhatsApp, Newsletter, Blog
- **Frontend**: Modern React UI with sorting, filtering, favorites, and sharing
- **API**: REST API with FastAPI, automatic OpenAPI docs
- **Admin Panel**: Manage sources, refresh feeds, monitor system

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for frontend development)
- Python 3.11+ (for backend development)

### Setup

1. **Clone and setup environment**
```bash
cd ai-news-dashboard
cp infra/.env.example .env
```

2. **Update environment variables** in `.env` with your API keys

3. **Start with Docker Compose**
```bash
docker-compose -f infra/docker-compose.yml up
```

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 📁 Project Structure

```
ai-news-dashboard/
├── backend/               # FastAPI backend
│   ├── ingestion/        # News fetchers (RSS, arXiv, HN, etc.)
│   ├── processing/       # Dedup, tagging, scoring, embeddings
│   ├── api/              # FastAPI endpoints
│   ├── db/               # Database models and migrations
│   ├── broadcast/        # Email, LinkedIn, WhatsApp, etc.
│   ├── ai/               # LLM integration, caption generation
│   ├── config.py         # Configuration
│   ├── worker.py         # Celery tasks
│   └── requirements.txt
├── frontend/             # Next.js frontend
│   ├── src/
│   │   ├── app/          # Next.js app routes
│   │   ├── components/   # React components
│   │   ├── hooks/        # Custom hooks
│   │   ├── lib/          # Utilities and API client
│   │   └── types/        # TypeScript types
│   ├── package.json
│   └── Dockerfile
├── infra/                # Infrastructure
│   ├── docker-compose.yml
│   ├── nginx/
│   ├── postgres/
│   ├── redis/
│   └── .env.example
├── docs/                 # Documentation
│   ├── architecture.md
│   ├── schema.md
│   ├── api.md
│   └── decisions.md
├── tests/                # Tests
└── README.md
```

## 🛠️ Development

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn api.main:app --reload
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

## 📊 Database Schema

- **sources**: News sources configuration
- **news_items**: Aggregated articles with embeddings
- **users**: User accounts with roles
- **favorites**: User bookmarked articles
- **broadcast_logs**: Tracking of broadcasts

## 🔌 API Endpoints

### News
- `GET /api/news` - Get news feed (sortable by date/impact/source)
- `GET /api/news/{id}` - Get single article

### Favorites
- `GET /api/favorites` - List favorites
- `POST /api/favorites/{news_id}` - Add to favorites
- `DELETE /api/favorites/{news_id}` - Remove from favorites

### Broadcasting
- `POST /api/broadcast/email` - Send via email
- `POST /api/broadcast/linkedin` - Share to LinkedIn
- `POST /api/broadcast/whatsapp` - Send via WhatsApp
- `POST /api/broadcast/newsletter` - Add to newsletter
- `POST /api/broadcast/blog` - Publish as blog

### Admin
- `GET /api/sources` - List sources
- `POST /api/refresh` - Refresh all news

## 📈 Performance Metrics

- **Ingestion Latency**: < 15 minutes (from source to dashboard)
- **Deduplication Precision**: ≥ 0.9
- **API Response Time**: < 200ms (50-item feed)
- **Uptime**: ≥ 90% (ingestion pipeline)

## 🚀 Deployment

### Fly.io
```bash
fly deploy
```

### Render
Push to GitHub and connect repository to Render

### Docker
```bash
docker build -t ai-news-dashboard:latest .
docker run -p 3000:3000 -p 8000:8000 ai-news-dashboard:latest
```

## 🔐 Environment Variables

Required environment variables (see `infra/.env.example`):
- `DATABASE_URL`: PostgreSQL connection string
- `OPENAI_API_KEY`: For summarization
- `SMTP_SERVER`, `SENDER_EMAIL`, `SENDER_PASSWORD`: For email
- `LINKEDIN_ACCESS_TOKEN`: For LinkedIn sharing
- `YOUTUBE_API_KEY`: For YouTube fetcher
- `JWT_SECRET`: For authentication

## 🧪 Testing

```bash
# Backend tests
pytest tests/

# Frontend tests
npm run test
```

## 📚 Documentation

- [Architecture Overview](./docs/architecture.md)
- [Database Schema](./docs/schema.md)
- [API Reference](./docs/api.md)
- [Technology Decisions](./docs/decisions.md)

## 🤝 Contributing

1. Create a feature branch (`git checkout -b feature/amazing-feature`)
2. Commit changes (`git commit -m 'Add amazing feature'`)
3. Push to branch (`git push origin feature/amazing-feature`)
4. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

## 👥 Authors

- AI News Dashboard Team

## 🙏 Acknowledgments

- All data sources: OpenAI, Google AI, Anthropic, arXiv, Hacker News, Reddit, YouTube, Product Hunt, Papers with Code
- Libraries: FastAPI, Next.js, SQLAlchemy, Sentence Transformers
