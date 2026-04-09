# All 5 tables

"""Initial schema with all 5 tables.
Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create sources table
    op.create_table(
        'sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False, unique=True),
        sa.Column('url', sa.String(), nullable=False, unique=True),
        sa.Column('source_type', sa.String(), nullable=False),
        sa.Column('active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sources_name', 'sources', ['name'])
    
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('role', sa.String(), default='user'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_email', 'users', ['email'])
    
    # Create news_items table
    op.create_table(
        'news_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('url', sa.String(), nullable=False, unique=True),
        sa.Column('published_at', sa.DateTime(), nullable=False),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('is_duplicate', sa.Boolean(), default=False),
        sa.Column('embedding', sa.JSON(), nullable=True),
        sa.Column('impact_score', sa.Integer(), default=0),
        sa.Column('author', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['sources.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_news_items_title', 'news_items', ['title'])
    op.create_index('ix_news_items_url', 'news_items', ['url'])
    op.create_index('ix_news_items_published_at', 'news_items', ['published_at'])
    
    # Create favorites table
    op.create_table(
        'favorites',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('news_item_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['news_item_id'], ['news_items.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_favorites_user_id', 'favorites', ['user_id'])
    
    # Create broadcast_logs table
    op.create_table(
        'broadcast_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('favorite_id', sa.Integer(), nullable=False),
        sa.Column('platform', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.Column('error_message', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['favorite_id'], ['favorites.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_broadcast_logs_favorite_id', 'broadcast_logs', ['favorite_id'])


def downgrade() -> None:
    op.drop_index('ix_broadcast_logs_favorite_id')
    op.drop_table('broadcast_logs')
    op.drop_index('ix_favorites_user_id')
    op.drop_table('favorites')
    op.drop_index('ix_news_items_published_at')
    op.drop_index('ix_news_items_url')
    op.drop_index('ix_news_items_title')
    op.drop_table('news_items')
    op.drop_index('ix_users_email')
    op.drop_table('users')
    op.drop_index('ix_sources_name')
    op.drop_table('sources')
