"""
Repository for categorized keyword database operations.

Supports:
- CRUD operations for ACTION, ENTITY, LOCATION keywords
- Bulk operations for efficiency
- Analytics queries for keyword performance
- Preloading keywords for high-performance matching
"""
from typing import Dict, List, Optional, Set, Tuple, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from ..db.keyword_models import KeywordV2, KeywordCategory, CrawlRun, KeywordStats, PostKeywordMatch
from .text_normalizer import normalize_keyword
from ..utils.logging import get_logger

logger = get_logger(__name__)


class KeywordRepositoryV2:
    """
    Repository for categorized keyword operations.
    
    Supports three keyword categories:
    - ACTION: Intent keywords (buy, sell, rent, lease, relocating, etc.)
    - ENTITY: Real-estate object keywords (house, apartment, condo, etc.)
    - LOCATION: California locations (cities, counties, neighborhoods)
    """
    
    def __init__(self, db: Session):
        """
        Initialize repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    # ─────────────────────────────────────────────────────────────────────────
    # KEYWORD CRUD OPERATIONS
    # ─────────────────────────────────────────────────────────────────────────
    
    def create_keyword(
        self,
        keyword: str,
        category: KeywordCategory,
        client_id: str = 'default',
        active: bool = True,
        priority: int = 1
    ) -> Optional[KeywordV2]:
        """
        Create a new keyword.
        
        Args:
            keyword: Original keyword text
            category: Category (ACTION, ENTITY, or LOCATION)
            client_id: Client identifier for multi-tenant support
            active: Whether keyword is active
            priority: Priority weight (reserved for future)
        
        Returns:
            Created KeywordV2 instance or None if exists
        """
        try:
            normalized = normalize_keyword(keyword)
            if not normalized:
                logger.warning(f"Empty keyword after normalization: {keyword}")
                return None
            
            # Check if already exists
            # Use string value for SQLite compatibility
            category_value = category.value if hasattr(category, 'value') else str(category)
            
            existing = self.db.query(KeywordV2).filter(
                and_(
                    KeywordV2.normalized_keyword == normalized,
                    KeywordV2.category == category_value,
                    KeywordV2.client_id == client_id
                )
            ).first()
            
            if existing:
                logger.debug(f"Keyword already exists: {keyword} ({category})")
                return existing
            
            # Use string value for SQLite compatibility
            category_value = category.value if hasattr(category, 'value') else str(category)
            
            kw = KeywordV2(
                keyword=keyword.strip(),
                normalized_keyword=normalized,
                category=category_value,
                client_id=client_id,
                active=active,
                priority=priority
            )
            
            self.db.add(kw)
            self.db.commit()
            self.db.refresh(kw)
            
            logger.debug(f"Created keyword: {keyword} ({category})")
            return kw
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create keyword {keyword}: {str(e)}")
            return None
    
    def create_keywords_bulk(
        self,
        keywords: List[Tuple[str, KeywordCategory]],
        client_id: str = 'default',
        active: bool = True
    ) -> int:
        """
        Create multiple keywords in bulk.
        Skips duplicates automatically.
        
        Args:
            keywords: List of (keyword, category) tuples
            client_id: Client identifier
            active: Whether keywords are active
        
        Returns:
            Number of keywords created
        """
        try:
            # Get existing normalized keywords to skip duplicates
            existing = set()
            for kw in self.db.query(KeywordV2.normalized_keyword, KeywordV2.category).filter(
                KeywordV2.client_id == client_id
            ).all():
                existing.add((kw.normalized_keyword, kw.category))
            
            to_create = []
            for keyword, category in keywords:
                normalized = normalize_keyword(keyword)
                if not normalized:
                    continue
                
                # Use string value for SQLite compatibility
                category_value = category.value if hasattr(category, 'value') else str(category)
                
                if (normalized, category_value) in existing:
                    continue
                
                to_create.append(KeywordV2(
                    keyword=keyword.strip(),
                    normalized_keyword=normalized,
                    category=category_value,
                    client_id=client_id,
                    active=active,
                    priority=1
                ))
                existing.add((normalized, category_value))
            
            if to_create:
                self.db.bulk_save_objects(to_create)
                self.db.commit()
            
            logger.info(f"Created {len(to_create)} keywords in bulk")
            return len(to_create)
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create keywords in bulk: {str(e)}")
            return 0
    
    def get_keyword_by_id(self, keyword_id: int) -> Optional[KeywordV2]:
        """Get keyword by ID."""
        return self.db.query(KeywordV2).filter(KeywordV2.id == keyword_id).first()
    
    def update_keyword(
        self,
        keyword_id: int,
        active: Optional[bool] = None,
        priority: Optional[int] = None
    ) -> Optional[KeywordV2]:
        """
        Update keyword properties.
        
        Args:
            keyword_id: Keyword ID
            active: New active status (optional)
            priority: New priority (optional)
        
        Returns:
            Updated keyword or None
        """
        try:
            kw = self.get_keyword_by_id(keyword_id)
            if not kw:
                return None
            
            if active is not None:
                kw.active = active
            if priority is not None:
                kw.priority = priority
            
            self.db.commit()
            self.db.refresh(kw)
            return kw
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update keyword {keyword_id}: {str(e)}")
            return None
    
    def delete_keyword(self, keyword_id: int) -> bool:
        """Delete keyword by ID."""
        try:
            kw = self.get_keyword_by_id(keyword_id)
            if not kw:
                return False
            
            self.db.delete(kw)
            self.db.commit()
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete keyword {keyword_id}: {str(e)}")
            return False
    
    # ─────────────────────────────────────────────────────────────────────────
    # KEYWORD RETRIEVAL
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_keywords_by_category(
        self,
        category: KeywordCategory,
        client_id: str = 'default',
        active_only: bool = True
    ) -> List[KeywordV2]:
        """
        Get all keywords for a specific category.
        
        Args:
            category: Category to filter by
            client_id: Client identifier
            active_only: Only return active keywords
        
        Returns:
            List of KeywordV2 instances
        """
        # Use string value for SQLite compatibility
        category_value = category.value if hasattr(category, 'value') else str(category)
        
        query = self.db.query(KeywordV2).filter(
            and_(
                KeywordV2.category == category_value,
                KeywordV2.client_id == client_id
            )
        )
        
        if active_only:
            query = query.filter(KeywordV2.active == True)
        
        return query.all()
    
    def get_normalized_keywords_by_category(
        self,
        category: KeywordCategory,
        client_id: str = 'default',
        active_only: bool = True
    ) -> Set[str]:
        """
        Get normalized keywords for a category as a set.
        Optimized for matching engine preloading.
        
        Args:
            category: Category to filter by
            client_id: Client identifier
            active_only: Only return active keywords
        
        Returns:
            Set of normalized keyword strings
        """
        # Use string value for SQLite compatibility
        category_value = category.value if hasattr(category, 'value') else str(category)
        
        query = self.db.query(KeywordV2.normalized_keyword).filter(
            and_(
                KeywordV2.category == category_value,
                KeywordV2.client_id == client_id
            )
        )
        
        if active_only:
            query = query.filter(KeywordV2.active == True)
        
        results = query.all()
        # Handle both tuple and object results
        if results and isinstance(results[0], tuple):
            return {kw[0] for kw in results}
        else:
            return {kw.normalized_keyword for kw in results}
    
    def get_all_keywords_grouped(
        self,
        client_id: str = 'default',
        active_only: bool = True
    ) -> Dict[str, Set[str]]:
        """
        Get all keywords grouped by category.
        Optimized for matching engine preloading.
        
        Args:
            client_id: Client identifier
            active_only: Only return active keywords
        
        Returns:
            Dictionary with 'action', 'intent_phrase', 'entity', 'location' keys
        """
        return {
            'action': self.get_normalized_keywords_by_category(
                KeywordCategory.ACTION, client_id, active_only
            ),
            'intent_phrase': self.get_normalized_keywords_by_category(
                KeywordCategory.INTENT_PHRASE, client_id, active_only
            ),
            'entity': self.get_normalized_keywords_by_category(
                KeywordCategory.ENTITY, client_id, active_only
            ),
            'location': self.get_normalized_keywords_by_category(
                KeywordCategory.LOCATION, client_id, active_only
            ),
        }
    
    def get_keyword_counts(self, client_id: str = 'default') -> Dict[str, int]:
        """
        Get count of keywords by category.
        
        Args:
            client_id: Client identifier
        
        Returns:
            Dictionary with counts per category
        """
        counts = {}
        for category in KeywordCategory:
            # Use string value for SQLite compatibility
            category_value = category.value if hasattr(category, 'value') else str(category)
            
            count = self.db.query(KeywordV2).filter(
                and_(
                    KeywordV2.category == category_value,
                    KeywordV2.client_id == client_id,
                    KeywordV2.active == True
                )
            ).count()
            counts[category.value.lower()] = count
        
        counts['total'] = sum(counts.values())
        return counts
    
    # ─────────────────────────────────────────────────────────────────────────
    # CRAWL RUN MANAGEMENT
    # ─────────────────────────────────────────────────────────────────────────
    
    def create_crawl_run(self) -> CrawlRun:
        """Create a new crawl run record."""
        run = CrawlRun(
            status='running',
            started_at=datetime.utcnow()
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        logger.info(f"Created crawl run {run.id}")
        return run
    
    def update_crawl_run(
        self,
        run_id: int,
        status: Optional[str] = None,
        total_fetched: Optional[int] = None,
        total_matched: Optional[int] = None,
        total_saved: Optional[int] = None,
        duplicates_skipped: Optional[int] = None,
        error_message: Optional[str] = None
    ) -> Optional[CrawlRun]:
        """Update crawl run statistics."""
        try:
            run = self.db.query(CrawlRun).filter(CrawlRun.id == run_id).first()
            if not run:
                return None
            
            if status:
                run.status = status
            if total_fetched is not None:
                run.total_fetched = total_fetched
            if total_matched is not None:
                run.total_matched = total_matched
            if total_saved is not None:
                run.total_saved = total_saved
            if duplicates_skipped is not None:
                run.duplicates_skipped = duplicates_skipped
            if error_message:
                run.error_message = error_message
            if status in ('completed', 'failed'):
                run.completed_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(run)
            return run
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update crawl run {run_id}: {str(e)}")
            return None
    
    def get_recent_crawl_runs(self, limit: int = 10) -> List[CrawlRun]:
        """Get recent crawl runs."""
        return self.db.query(CrawlRun).order_by(
            desc(CrawlRun.started_at)
        ).limit(limit).all()
    
    # ─────────────────────────────────────────────────────────────────────────
    # KEYWORD STATS / ANALYTICS
    # ─────────────────────────────────────────────────────────────────────────
    
    def record_keyword_stats(
        self,
        crawl_run_id: int,
        keyword_stats: Dict[str, Tuple[int, int]]
    ) -> int:
        """
        Record keyword statistics for a crawl run.
        
        Args:
            crawl_run_id: Crawl run ID
            keyword_stats: Dict of {normalized_keyword: (matched_count, filtered_count)}
        
        Returns:
            Number of stats records created
        """
        try:
            # Get keyword IDs by normalized keyword
            keywords = self.db.query(KeywordV2).filter(
                KeywordV2.normalized_keyword.in_(keyword_stats.keys())
            ).all()
            
            keyword_id_map = {kw.normalized_keyword: kw.id for kw in keywords}
            
            stats_to_create = []
            for normalized, (matched, filtered) in keyword_stats.items():
                keyword_id = keyword_id_map.get(normalized)
                if not keyword_id:
                    continue
                
                stats_to_create.append(KeywordStats(
                    keyword_id=keyword_id,
                    crawl_run_id=crawl_run_id,
                    matched_count=matched,
                    filtered_count=filtered
                ))
            
            if stats_to_create:
                self.db.bulk_save_objects(stats_to_create)
                self.db.commit()
            
            logger.info(f"Recorded stats for {len(stats_to_create)} keywords")
            return len(stats_to_create)
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to record keyword stats: {str(e)}")
            return 0
    
    def get_keyword_analytics(
        self,
        client_id: str = 'default',
        limit: int = 100
    ) -> Dict[str, Dict[str, int]]:
        """
        Get aggregated keyword analytics.
        
        Args:
            client_id: Client identifier
            limit: Maximum keywords to return per category
        
        Returns:
            Dictionary with keyword performance: {keyword: {matched: X, kept: Y}}
        """
        # Aggregate stats across all crawl runs
        results = self.db.query(
            KeywordV2.keyword,
            KeywordV2.category,
            func.sum(KeywordStats.matched_count).label('total_matched'),
            func.sum(KeywordStats.filtered_count).label('total_kept')
        ).join(
            KeywordStats, KeywordV2.id == KeywordStats.keyword_id
        ).filter(
            KeywordV2.client_id == client_id
        ).group_by(
            KeywordV2.keyword, KeywordV2.category
        ).order_by(
            desc('total_matched')
        ).limit(limit).all()
        
        analytics = {}
        for row in results:
            analytics[row.keyword] = {
                'category': row.category.value,
                'matched': row.total_matched or 0,
                'kept': row.total_kept or 0
            }
        
        return analytics
    
    def get_keyword_analytics_by_run(
        self,
        crawl_run_id: int
    ) -> Dict[str, Dict[str, int]]:
        """
        Get keyword analytics for a specific crawl run.
        
        Args:
            crawl_run_id: Crawl run ID
        
        Returns:
            Dictionary with keyword performance
        """
        results = self.db.query(
            KeywordV2.keyword,
            KeywordV2.category,
            KeywordStats.matched_count,
            KeywordStats.filtered_count
        ).join(
            KeywordStats, KeywordV2.id == KeywordStats.keyword_id
        ).filter(
            KeywordStats.crawl_run_id == crawl_run_id
        ).all()
        
        analytics = {}
        for row in results:
            analytics[row.keyword] = {
                'category': row.category.value,
                'matched': row.matched_count or 0,
                'kept': row.filtered_count or 0
            }
        
        return analytics
    
    # ─────────────────────────────────────────────────────────────────────────
    # POST KEYWORD MATCH RECORDING
    # ─────────────────────────────────────────────────────────────────────────
    
    def record_post_match(
        self,
        post_id: int,
        reddit_post_id: str,
        matched_action: List[str],
        matched_intent_phrases: List[str],
        matched_entity: List[str],
        matched_location: List[str],
        crawl_run_id: Optional[int] = None
    ) -> Optional[PostKeywordMatch]:
        """
        Record matched keywords for a post.
        
        Args:
            post_id: Internal post ID
            reddit_post_id: Reddit post ID
            matched_action: List of matched ACTION keywords
            matched_intent_phrases: List of matched INTENT_PHRASE keywords
            matched_entity: List of matched ENTITY keywords
            matched_location: List of matched LOCATION keywords
            crawl_run_id: Optional crawl run ID
        
        Returns:
            Created PostKeywordMatch or None
        """
        try:
            # Check if already exists
            existing = self.db.query(PostKeywordMatch).filter(
                PostKeywordMatch.post_id == post_id
            ).first()
            
            if existing:
                # Update existing record
                existing.matched_action_keywords = matched_action
                existing.matched_intent_phrases = matched_intent_phrases
                existing.matched_entity_keywords = matched_entity
                existing.matched_location_keywords = matched_location
                existing.crawl_run_id = crawl_run_id
                existing.match_summary = existing.generate_summary()
                self.db.commit()
                self.db.refresh(existing)
                return existing
            
            match = PostKeywordMatch(
                post_id=post_id,
                reddit_post_id=reddit_post_id,
                crawl_run_id=crawl_run_id,
                matched_action_keywords=matched_action,
                matched_intent_phrases=matched_intent_phrases,
                matched_entity_keywords=matched_entity,
                matched_location_keywords=matched_location
            )
            match.match_summary = match.generate_summary()
            
            self.db.add(match)
            self.db.commit()
            self.db.refresh(match)
            
            return match
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to record post match for {post_id}: {str(e)}")
            return None
    
    def get_post_match(self, post_id: int) -> Optional[PostKeywordMatch]:
        """Get keyword match info for a post."""
        return self.db.query(PostKeywordMatch).filter(
            PostKeywordMatch.post_id == post_id
        ).first()
    
    def get_post_match_by_reddit_id(self, reddit_post_id: str) -> Optional[PostKeywordMatch]:
        """Get keyword match info by Reddit post ID."""
        return self.db.query(PostKeywordMatch).filter(
            PostKeywordMatch.reddit_post_id == reddit_post_id
        ).first()
    
    # ─────────────────────────────────────────────────────────────────────────
    # DROP REASON RECORDING
    # ─────────────────────────────────────────────────────────────────────────
    
    def record_drop_reason(
        self,
        reddit_post_id: str,
        subreddit: str,
        title: str,
        failed_reasons: List[str],
        matched_action: List[str],
        matched_intent_phrases: List[str],
        matched_entity: List[str],
        matched_location: List[str],
        inferred_location: Optional[str],
        crawl_run_id: int
    ) -> Optional['DropReason']:
        """
        Record drop reason for a discarded post.
        
        Args:
            reddit_post_id: Reddit post ID
            subreddit: Subreddit name
            title: Post title
            failed_reasons: List of failure reason codes
            matched_action: Matched ACTION keywords
            matched_intent_phrases: Matched INTENT_PHRASE keywords
            matched_entity: Matched ENTITY keywords
            matched_location: Matched LOCATION keywords
            inferred_location: Location inferred from subreddit
            crawl_run_id: Crawl run ID
        
        Returns:
            Created DropReason or None
        """
        try:
            from ..db.keyword_models import DropReason
            
            drop_reason = DropReason(
                reddit_post_id=reddit_post_id,
                crawl_run_id=crawl_run_id,
                subreddit=subreddit,
                title=title[:500] if title else None,
                failed_reasons=failed_reasons,
                matched_action_keywords=matched_action,
                matched_intent_phrases=matched_intent_phrases,
                matched_entity_keywords=matched_entity,
                matched_location_keywords=matched_location,
                inferred_location_from_subreddit=inferred_location
            )
            
            self.db.add(drop_reason)
            self.db.commit()
            self.db.refresh(drop_reason)
            
            return drop_reason
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to record drop reason for {reddit_post_id}: {str(e)}")
            return None
    
    def record_drop_reasons_bulk(
        self,
        drop_reasons: List[Dict[str, Any]],
        crawl_run_id: int
    ) -> int:
        """
        Record multiple drop reasons in bulk.
        
        Args:
            drop_reasons: List of drop reason dictionaries
            crawl_run_id: Crawl run ID
        
        Returns:
            Number of drop reasons recorded
        """
        try:
            from ..db.keyword_models import DropReason
            
            to_create = []
            for reason_data in drop_reasons:
                to_create.append(DropReason(
                    reddit_post_id=reason_data.get('reddit_post_id', ''),
                    crawl_run_id=crawl_run_id,
                    subreddit=reason_data.get('subreddit'),
                    title=(reason_data.get('title') or '')[:500],
                    failed_reasons=reason_data.get('failed_reasons', []),
                    matched_action_keywords=reason_data.get('matched_action_keywords', []),
                    matched_intent_phrases=reason_data.get('matched_intent_phrases', []),
                    matched_entity_keywords=reason_data.get('matched_entity_keywords', []),
                    matched_location_keywords=reason_data.get('matched_location_keywords', []),
                    inferred_location_from_subreddit=reason_data.get('inferred_location_from_subreddit')
                ))
            
            if to_create:
                self.db.bulk_save_objects(to_create)
                self.db.commit()
            
            logger.info(f"Recorded {len(to_create)} drop reasons")
            return len(to_create)
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to record drop reasons in bulk: {str(e)}")
            return 0

