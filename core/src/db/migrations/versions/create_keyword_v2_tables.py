"""Create keyword v2 tables for high-precision filtering

Revision ID: keyword_v2_001
Revises: 48aab251e87b
Create Date: 2024-12-27

Tables created:
- keywords_v2: Categorized keywords (ACTION, ENTITY, LOCATION)
- crawl_runs: Crawl execution tracking
- keyword_stats: Keyword performance per crawl run
- post_keyword_matches: Matched keywords per post (transparency)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'keyword_v2_001'
down_revision = '48aab251e87b'
branch_labels = None
depends_on = None


def upgrade():
    # Note: Using String instead of Enum for SQLite compatibility
    # SQLite doesn't support native Enum types
    
    # Create keywords_v2 table
    op.create_table(
        'keywords_v2',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('keyword', sa.String(200), nullable=False),
        sa.Column('normalized_keyword', sa.String(200), nullable=False),
        sa.Column('category', sa.String(20), nullable=False),  # ACTION, INTENT_PHRASE, ENTITY, or LOCATION
        sa.Column('active', sa.Boolean(), nullable=False, default=True),
        sa.Column('priority', sa.Integer(), nullable=False, default=1),
        sa.Column('client_id', sa.String(100), nullable=True, default='default'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('normalized_keyword', 'category', 'client_id', name='uq_keyword_category_client')
    )
    op.create_index('idx_keyword_v2_keyword', 'keywords_v2', ['keyword'])
    op.create_index('idx_keyword_v2_normalized', 'keywords_v2', ['normalized_keyword'])
    op.create_index('idx_keyword_v2_category', 'keywords_v2', ['category'])
    op.create_index('idx_keyword_v2_active', 'keywords_v2', ['active'])
    op.create_index('idx_keyword_v2_client', 'keywords_v2', ['client_id'])
    op.create_index('idx_keyword_v2_category_active', 'keywords_v2', ['category', 'active'])
    op.create_index('idx_keyword_v2_client_active', 'keywords_v2', ['client_id', 'active'])
    op.create_index('idx_keyword_v2_normalized_category', 'keywords_v2', ['normalized_keyword', 'category'])
    
    # Create crawl_runs table
    op.create_table(
        'crawl_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('total_fetched', sa.Integer(), nullable=False, default=0),
        sa.Column('total_matched', sa.Integer(), nullable=False, default=0),
        sa.Column('total_saved', sa.Integer(), nullable=False, default=0),
        sa.Column('duplicates_skipped', sa.Integer(), nullable=False, default=0),
        sa.Column('status', sa.String(20), nullable=False, default='running'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_crawl_run_started', 'crawl_runs', ['started_at'])
    op.create_index('idx_crawl_run_status', 'crawl_runs', ['status'])
    op.create_index('idx_crawl_run_status_started', 'crawl_runs', ['status', 'started_at'])
    
    # Create keyword_stats table
    op.create_table(
        'keyword_stats',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('keyword_id', sa.Integer(), nullable=False),
        sa.Column('crawl_run_id', sa.Integer(), nullable=False),
        sa.Column('matched_count', sa.Integer(), nullable=False, default=0),
        sa.Column('filtered_count', sa.Integer(), nullable=False, default=0),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['keyword_id'], ['keywords_v2.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['crawl_run_id'], ['crawl_runs.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('keyword_id', 'crawl_run_id', name='uq_keyword_crawl_run')
    )
    op.create_index('idx_keyword_stats_keyword', 'keyword_stats', ['keyword_id'])
    op.create_index('idx_keyword_stats_crawl', 'keyword_stats', ['crawl_run_id'])
    op.create_index('idx_keyword_stats_crawl_keyword', 'keyword_stats', ['crawl_run_id', 'keyword_id'])
    
    # Create post_keyword_matches table
    op.create_table(
        'post_keyword_matches',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('crawl_run_id', sa.Integer(), nullable=True),
        sa.Column('reddit_post_id', sa.String(50), nullable=True),
        sa.Column('matched_action_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_entity_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_location_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('match_summary', sa.String(500), nullable=True),
        sa.Column('matched_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['crawl_run_id'], ['crawl_runs.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('post_id', name='uq_post_keyword_match')
    )
    op.create_index('idx_post_match_post', 'post_keyword_matches', ['post_id'])
    op.create_index('idx_post_match_reddit_id', 'post_keyword_matches', ['reddit_post_id'])
    op.create_index('idx_post_match_crawl_run', 'post_keyword_matches', ['crawl_run_id'])


def downgrade():
    # Drop tables in reverse order
    op.drop_table('post_keyword_matches')
    op.drop_table('keyword_stats')
    op.drop_table('crawl_runs')
    op.drop_table('keywords_v2')
    
    # No enum to drop (using String for SQLite compatibility)


