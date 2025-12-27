"""Add INTENT_PHRASE category and drop_reasons table

Revision ID: keyword_v3_001
Revises: keyword_v2_001
Create Date: 2024-12-27

Changes:
- Add INTENT_PHRASE to KeywordCategory enum
- Add drop_reasons table for logging discarded posts
- Add matched_intent_phrases to post_keyword_matches
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'keyword_v3_001'
down_revision = 'keyword_v2_001'
branch_labels = None
depends_on = None


def upgrade():
    # Note: Using String for category (SQLite doesn't support Enum)
    # No migration needed for category type - already using String
    
    # Add drop_reasons table
    op.create_table(
        'drop_reasons',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('reddit_post_id', sa.String(50), nullable=False),
        sa.Column('crawl_run_id', sa.Integer(), nullable=False),
        sa.Column('subreddit', sa.String(100), nullable=True),
        sa.Column('title', sa.String(500), nullable=True),
        sa.Column('failed_reasons', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_action_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_intent_phrases', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_entity_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('matched_location_keywords', sa.JSON(), nullable=False, default=[]),
        sa.Column('inferred_location_from_subreddit', sa.String(200), nullable=True),
        sa.Column('dropped_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['crawl_run_id'], ['crawl_runs.id'], ondelete='CASCADE')
    )
    op.create_index('idx_drop_reason_reddit_id', 'drop_reasons', ['reddit_post_id'])
    op.create_index('idx_drop_reason_crawl_run', 'drop_reasons', ['crawl_run_id', 'dropped_at'])
    op.create_index('idx_drop_reason_subreddit', 'drop_reasons', ['subreddit', 'dropped_at'])
    
    # Add matched_intent_phrases to post_keyword_matches
    op.add_column('post_keyword_matches', sa.Column('matched_intent_phrases', sa.JSON(), nullable=False, server_default='[]'))


def downgrade():
    op.drop_column('post_keyword_matches', 'matched_intent_phrases')
    op.drop_table('drop_reasons')


