# Technology Decisions

## Backend Stack
- **FastAPI**: Modern async Python framework with auto-generated OpenAPI docs
- **PostgreSQL**: Reliable relational database with pgvector for embeddings
- **SQLAlchemy**: ORM with async support for type safety
- **Celery + Redis**: Distributed task queue for background jobs
- **Pydantic**: Data validation and serialization

## Why FastAPI?
- Native async/await support for high-concurrency ingestion
- Automatic API documentation with Swagger UI
- Built-in dependency injection for clean code
- Performance comparable to Go/Node frameworks

## Frontend Stack
- **Next.js 14**: Server-side rendering + static generation
- **React 18**: Component-based UI library
- **TypeScript**: Type safety for frontend code
- **Tailwind CSS**: Utility-first CSS for rapid development

## Data Processing
- **Sentence Transformers**: For semantic embeddings and deduplication
- **scikit-learn**: Clustering similar stories
- **spaCy**: Entity extraction and NLP

## Broadcasting
- **SendGrid/SMTP**: Email delivery
- **LinkedIn API**: Direct integration (with wrapper)
- **WhatsApp Business API**: Message delivery (mocked in MVP)
- **Celery**: Async job processing

## Deployment
- **Docker**: Containerization for reproducibility
- **docker-compose**: Local development orchestration
- **Fly.io / Render**: Serverless deployment options
- **GitHub Actions**: CI/CD pipeline

## Why This Stack?
1. Python for rapid prototyping + strong ML ecosystem
2. Async architecture for real-time news ingestion (<15min latency)
3. Containerization for easy deployment to any platform
4. Type safety with TypeScript + Pydantic for reliability
