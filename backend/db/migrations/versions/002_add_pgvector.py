# Optional: vector column on news_items

"""Add pgvector support for embeddings.
Revision ID: 002
Revises: 001
Create Date: 2024-01-02 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    
    # Add vector column for embeddings
    op.add_column(
        'news_items',
        sa.Column('embedding_vector', sa.String(), nullable=True)  # Store as JSON string
    )


def downgrade() -> None:
    op.drop_column('news_items', 'embedding_vector')
