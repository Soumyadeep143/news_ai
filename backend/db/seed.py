# Seed sources registry & test data

import asyncio
from database import async_session, init_db
from models.source import Source
from ingestion.sources_registry import SOURCES_REGISTRY


async def seed_sources():
    """Seed initial sources data"""
    async with async_session() as session:
        # Add RSS sources
        rss_sources = [
            Source(
                name="OpenAI Blog",
                url="https://openai.com/blog/rss.xml",
                source_type="rss",
                active=True
            ),
            Source(
                name="Google AI Blog",
                url="https://ai.googleblog.com/feeds/posts/default",
                source_type="rss",
                active=True
            ),
            Source(
                name="Anthropic Blog",
                url="https://www.anthropic.com/news.rss",
                source_type="rss",
                active=True
            ),
            Source(
                name="arXiv",
                url="https://arxiv.org/api/v1/query",
                source_type="api",
                active=True
            ),
            Source(
                name="Hacker News",
                url="https://hn.algolia.com/api/v1/search",
                source_type="api",
                active=True
            ),
            Source(
                name="Reddit",
                url="https://reddit.com",
                source_type="api",
                active=True
            ),
            Source(
                name="YouTube",
                url="https://youtube.com",
                source_type="api",
                active=True
            ),
            Source(
                name="Product Hunt",
                url="https://producthunt.com",
                source_type="api",
                active=True
            ),
            Source(
                name="Papers with Code",
                url="https://paperswithcode.com",
                source_type="api",
                active=True
            ),
        ]
        
        session.add_all(rss_sources)
        await session.commit()
        print(f"Seeded {len(rss_sources)} sources")


async def main():
    """Run seed operations"""
    await init_db()
    await seed_sources()
    print("Seeding completed!")


if __name__ == "__main__":
    asyncio.run(main())
