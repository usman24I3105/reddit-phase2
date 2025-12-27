"""
SQLAlchemy models for the high-precision keyword filtering engine.

Categories:
- ACTION: Intent keywords (buy, sell, rent, lease, relocating, etc.)
- INTENT_PHRASE: Intent phrases (looking for, anyone know, recommend, etc.)
- ENTITY: Real-estate object keywords (house, apartment, condo, etc.)
- LOCATION: California cities, neighborhoods, counties

Matching Rule: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Index, Boolean, 
    ForeignKey, UniqueConstraint, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class KeywordCategory(str, Enum):
    """Keyword category enumeration"""
    ACTION = "ACTION"           # Intent words: buy, sell, rent, lease, relocating
    INTENT_PHRASE = "INTENT_PHRASE"  # Intent phrases: looking for, anyone know, recommend
    ENTITY = "ENTITY"           # Object words: house, apartment, condo, property
    LOCATION = "LOCATION"       # California places: cities, neighborhoods, counties


class KeywordV2(Base):
    """
    High-precision keyword model with categorization.
    
    Categories:
    - ACTION: Intent keywords (e.g., buy, sell, rent, lease, relocating, moving)
    - ENTITY: Real-estate entity keywords (e.g., house, apartment, condo, home)
    - LOCATION: California locations (cities, neighborhoods, counties)
    
    Each keyword must belong to exactly one category.
    """
    __tablename__ = 'keywords_v2'
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Original keyword text (preserved for display)
    keyword = Column(
        String(200),
        nullable=False,
        index=True,
        comment="Original keyword text"
    )
    
    # Normalized keyword for matching (lowercase, no punctuation)
    normalized_keyword = Column(
        String(200),
        nullable=False,
        index=True,
        comment="Normalized keyword for efficient matching"
    )
    
    # Category: ACTION, ENTITY, INTENT_PHRASE, or LOCATION
    # Using String for SQLite compatibility (SQLite doesn't support Enum natively)
    category = Column(
        String(20),
        nullable=False,
        index=True,
        comment="Keyword category: ACTION, INTENT_PHRASE, ENTITY, or LOCATION"
    )
    
    # Enable/disable keyword
    active = Column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether this keyword is active for matching"
    )
    
    # Priority weight (for future use - do not implement yet)
    priority = Column(
        Integer,
        nullable=False,
        default=1,
        comment="Priority weight (1=normal, higher=more important) - reserved for future"
    )
    
    # Client identifier (for future per-client isolation)
    client_id = Column(
        String(100),
        nullable=True,
        index=True,
        default='default',
        comment="Client identifier for multi-tenant support"
    )
    
    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When this keyword was created"
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="When this keyword was last updated"
    )
    
    # Relationships
    stats = relationship("KeywordStats", back_populates="keyword", cascade="all, delete-orphan")
    
    # Indexes for common queries
    __table_args__ = (
        UniqueConstraint('normalized_keyword', 'category', 'client_id', name='uq_keyword_category_client'),
        Index('idx_keyword_v2_category_active', 'category', 'active'),
        Index('idx_keyword_v2_client_active', 'client_id', 'active'),
        Index('idx_keyword_v2_normalized_category', 'normalized_keyword', 'category'),
    )
    
    def __repr__(self):
        return f"<KeywordV2(id={self.id}, keyword={self.keyword}, category={self.category}, active={self.active})>"
    
    def to_dict(self) -> dict:
        """Convert model instance to dictionary"""
        # Category is stored as string, return as-is
        return {
            'id': self.id,
            'keyword': self.keyword,
            'normalized_keyword': self.normalized_keyword,
            'category': self.category,  # Already a string
            'active': self.active,
            'priority': self.priority,
            'client_id': self.client_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    @property
    def category_enum(self) -> Optional[KeywordCategory]:
        """Get category as enum (for type checking)."""
        if not self.category:
            return None
        try:
            return KeywordCategory(self.category)
        except ValueError:
            return None


class CrawlRun(Base):
    """
    Represents a single crawl execution.
    Used to track keyword performance per crawl run.
    """
    __tablename__ = 'crawl_runs'
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Run metadata
    started_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="When the crawl run started"
    )
    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the crawl run completed"
    )
    
    # Run statistics
    total_fetched = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Total posts fetched from Reddit"
    )
    total_matched = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Posts that matched keyword rules"
    )
    total_saved = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Posts saved to database (after dedup)"
    )
    duplicates_skipped = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Duplicate posts skipped"
    )
    
    # Status
    status = Column(
        String(20),
        nullable=False,
        default='running',
        index=True,
        comment="Run status: running, completed, failed"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="Error message if run failed"
    )
    
    # Relationships
    keyword_stats = relationship("KeywordStats", back_populates="crawl_run", cascade="all, delete-orphan")
    post_matches = relationship("PostKeywordMatch", back_populates="crawl_run", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_crawl_run_status_started', 'status', 'started_at'),
    )
    
    def __repr__(self):
        return f"<CrawlRun(id={self.id}, status={self.status}, started_at={self.started_at})>"
    
    def to_dict(self) -> dict:
        """Convert model instance to dictionary"""
        return {
            'id': self.id,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'total_fetched': self.total_fetched,
            'total_matched': self.total_matched,
            'total_saved': self.total_saved,
            'duplicates_skipped': self.duplicates_skipped,
            'status': self.status,
            'error_message': self.error_message,
        }


class KeywordStats(Base):
    """
    Keyword statistics per crawl run.
    Tracks how many posts each keyword matched and filtered.
    """
    __tablename__ = 'keyword_stats'
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    keyword_id = Column(
        Integer,
        ForeignKey('keywords_v2.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment="Reference to keywords_v2.id"
    )
    crawl_run_id = Column(
        Integer,
        ForeignKey('crawl_runs.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment="Reference to crawl_runs.id"
    )
    
    # Statistics
    matched_count = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of posts this keyword matched"
    )
    filtered_count = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of posts kept after full filter (all 3 categories matched)"
    )
    
    # Relationships
    keyword = relationship("KeywordV2", back_populates="stats")
    crawl_run = relationship("CrawlRun", back_populates="keyword_stats")
    
    # Indexes
    __table_args__ = (
        UniqueConstraint('keyword_id', 'crawl_run_id', name='uq_keyword_crawl_run'),
        Index('idx_keyword_stats_crawl', 'crawl_run_id', 'keyword_id'),
    )
    
    def __repr__(self):
        return f"<KeywordStats(keyword_id={self.keyword_id}, crawl_run_id={self.crawl_run_id}, matched={self.matched_count}, kept={self.filtered_count})>"
    
    def to_dict(self) -> dict:
        """Convert model instance to dictionary"""
        return {
            'id': self.id,
            'keyword_id': self.keyword_id,
            'crawl_run_id': self.crawl_run_id,
            'matched_count': self.matched_count,
            'filtered_count': self.filtered_count,
        }


class PostKeywordMatch(Base):
    """
    Stores matched keywords for each accepted post.
    Provides full transparency on why a post was kept.
    """
    __tablename__ = 'post_keyword_matches'
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    post_id = Column(
        Integer,
        ForeignKey('posts.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment="Reference to posts.id"
    )
    crawl_run_id = Column(
        Integer,
        ForeignKey('crawl_runs.id', ondelete='CASCADE'),
        nullable=True,
        index=True,
        comment="Reference to crawl_runs.id"
    )
    
    # Reddit post ID for easy lookup
    reddit_post_id = Column(
        String(50),
        nullable=True,
        index=True,
        comment="Reddit post ID for easy lookup"
    )
    
    # Matched keywords by category (stored as JSON arrays)
    matched_action_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="List of matched ACTION keywords"
    )
    matched_intent_phrases = Column(
        JSON,
        nullable=False,
        default=list,
        comment="List of matched INTENT_PHRASE keywords"
    )
    matched_entity_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="List of matched ENTITY keywords"
    )
    matched_location_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="List of matched LOCATION keywords"
    )
    
    # Match summary for display
    match_summary = Column(
        String(500),
        nullable=True,
        comment="Human-readable match summary (e.g., 'rent + apartment + Sacramento')"
    )
    
    # Timestamp
    matched_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When this match was recorded"
    )
    
    # Relationships
    crawl_run = relationship("CrawlRun", back_populates="post_matches")
    
    # Indexes
    __table_args__ = (
        UniqueConstraint('post_id', name='uq_post_keyword_match'),
        Index('idx_post_match_reddit_id', 'reddit_post_id'),
        Index('idx_post_match_crawl_run', 'crawl_run_id'),
    )
    
    def __repr__(self):
        return f"<PostKeywordMatch(post_id={self.post_id}, summary={self.match_summary})>"
    
    def to_dict(self) -> dict:
        """Convert model instance to dictionary"""
        return {
            'id': self.id,
            'post_id': self.post_id,
            'crawl_run_id': self.crawl_run_id,
            'reddit_post_id': self.reddit_post_id,
            'matched_action_keywords': self.matched_action_keywords or [],
            'matched_intent_phrases': self.matched_intent_phrases or [],
            'matched_entity_keywords': self.matched_entity_keywords or [],
            'matched_location_keywords': self.matched_location_keywords or [],
            'match_summary': self.match_summary,
            'matched_at': self.matched_at.isoformat() if self.matched_at else None,
        }
    
    def generate_summary(self) -> str:
        """Generate a human-readable match summary"""
        parts = []
        if self.matched_action_keywords:
            parts.append(self.matched_action_keywords[0])
        if self.matched_entity_keywords:
            parts.append(self.matched_entity_keywords[0])
        if self.matched_location_keywords:
            parts.append(self.matched_location_keywords[0])
        return ' + '.join(parts) if parts else ''


class DropReason(Base):
    """
    Stores drop reasons for discarded posts.
    
    Provides full transparency on why posts were rejected.
    Used for debugging and analytics.
    """
    __tablename__ = 'drop_reasons'
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Post identification
    reddit_post_id = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Reddit post ID"
    )
    crawl_run_id = Column(
        Integer,
        ForeignKey('crawl_runs.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment="Crawl run ID"
    )
    
    # Post metadata
    subreddit = Column(
        String(100),
        nullable=True,
        index=True,
        comment="Subreddit name"
    )
    title = Column(
        String(500),
        nullable=True,
        comment="Post title"
    )
    
    # Drop reasons (array of reason codes)
    failed_reasons = Column(
        JSON,
        nullable=False,
        default=list,
        comment="Array of failure reason codes: NO_ACTION_OR_INTENT, NO_ENTITY, NO_LOCATION, OUTSIDE_CALIFORNIA"
    )
    
    # Matched keywords (for debugging)
    matched_action_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="ACTION keywords that matched (if any)"
    )
    matched_intent_phrases = Column(
        JSON,
        nullable=False,
        default=list,
        comment="INTENT_PHRASE keywords that matched (if any)"
    )
    matched_entity_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="ENTITY keywords that matched (if any)"
    )
    matched_location_keywords = Column(
        JSON,
        nullable=False,
        default=list,
        comment="LOCATION keywords that matched (if any)"
    )
    
    # Subreddit-based location inference
    inferred_location_from_subreddit = Column(
        String(200),
        nullable=True,
        comment="Location inferred from subreddit name (e.g., 'Sacramento' from r/Sacramento)"
    )
    
    # Timestamp
    dropped_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="When this post was dropped"
    )
    
    # Relationships
    crawl_run = relationship("CrawlRun")
    
    # Indexes
    __table_args__ = (
        Index('idx_drop_reason_crawl_run', 'crawl_run_id', 'dropped_at'),
        Index('idx_drop_reason_subreddit', 'subreddit', 'dropped_at'),
        Index('idx_drop_reason_reasons', 'failed_reasons'),
    )
    
    def __repr__(self):
        return f"<DropReason(reddit_post_id={self.reddit_post_id}, reasons={self.failed_reasons})>"
    
    def to_dict(self) -> dict:
        """Convert model instance to dictionary"""
        return {
            'id': self.id,
            'reddit_post_id': self.reddit_post_id,
            'crawl_run_id': self.crawl_run_id,
            'subreddit': self.subreddit,
            'title': self.title,
            'failed_reasons': self.failed_reasons or [],
            'matched_action_keywords': self.matched_action_keywords or [],
            'matched_intent_phrases': self.matched_intent_phrases or [],
            'matched_entity_keywords': self.matched_entity_keywords or [],
            'matched_location_keywords': self.matched_location_keywords or [],
            'inferred_location_from_subreddit': self.inferred_location_from_subreddit,
            'dropped_at': self.dropped_at.isoformat() if self.dropped_at else None,
        }

