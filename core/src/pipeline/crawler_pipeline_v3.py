"""
Enhanced crawler pipeline with soft-pass mode and drop-reason logging.

Pipeline stages:
1. Fetch posts from Reddit
2. Normalize text
3. Apply enhanced keyword filter (ACTION|INTENT_PHRASE + ENTITY + LOCATION)
4. Separate strict vs soft passes
5. Deduplicate
6. Persist to database (strict → pending_strict, soft → pending_soft)
7. Record keyword match info
8. Log drop reasons for all discarded posts
9. Update analytics

Matching Rule:
- STRICT: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)
- SOFT: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 LOCATION) AND (weak entity)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from ..reddit.fetcher import RedditFetcher
from ..filters.keyword_filter_v3 import KeywordFilterV3, PostStatus
from ..filters.intent_filter import IntentFilter
from ..deduplication.deduplicator import Deduplicator
from ..storage.factory import get_storage_backend
from ..config.settings import StorageConfig
from ..db.session import SessionLocal
from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
from ..utils.logging import get_logger
from ..utils.exceptions import CrawlerException

logger = get_logger(__name__)


class CrawlerPipelineV3:
    """
    Enhanced pipeline with soft-pass mode and drop-reason logging.
    
    Key features:
    - INTENT_PHRASE fallback for posts without explicit ACTION keywords
    - Soft-pass mode: pending_strict (full match) vs pending_soft (weak entity)
    - Drop-reason logging for all discarded posts
    - Subreddit-based location inference
    """
    
    def __init__(self, client_id: str = 'default', enable_ad_filter: bool = True):
        """
        Initialize the pipeline.
        
        Args:
            client_id: Client identifier
            enable_ad_filter: Whether to filter advertisements
        """
        self.client_id = client_id
        self.enable_ad_filter = enable_ad_filter
        
        # Initialize fetcher
        self.fetcher = RedditFetcher()
        
        # Initialize enhanced keyword filter from database
        db = SessionLocal()
        try:
            self.keyword_filter = KeywordFilterV3.from_database(db, client_id=client_id)
            self.keyword_repo = KeywordRepositoryV2(db)
        finally:
            db.close()
        
        # Initialize optional ad filter
        if enable_ad_filter:
            self.intent_filter = IntentFilter()
        else:
            self.intent_filter = None
        
        # Initialize storage
        self.storage = get_storage_backend()
        
        # Initialize deduplicator
        existing_post_ids = self.storage.get_existing_post_ids()
        existing_permalinks = self.storage.get_existing_permalinks()
        self.deduplicator = Deduplicator(existing_post_ids, existing_permalinks)
        
        logger.info(f"CrawlerPipelineV3 initialized (client_id={client_id}, ad_filter={enable_ad_filter})")
    
    def run(self) -> Dict[str, Any]:
        """
        Execute the enhanced pipeline.
        
        Returns:
            Dictionary with pipeline execution results
        """
        db = SessionLocal()
        try:
            repo = KeywordRepositoryV2(db)
            
            # Create crawl run record
            crawl_run = repo.create_crawl_run()
            logger.info(f"Starting crawl run {crawl_run.id}")
            
            try:
                result = self._execute_pipeline(db, repo, crawl_run.id)
                
                # Update crawl run with results
                repo.update_crawl_run(
                    crawl_run.id,
                    status='completed',
                    total_fetched=result['total_fetched'],
                    total_matched=result.get('total_matched', 0),
                    total_saved=result['total_saved'],
                    duplicates_skipped=result['duplicates_skipped']
                )
                
                logger.info(f"Crawl run {crawl_run.id} completed successfully")
                result['crawl_run_id'] = crawl_run.id
                return result
                
            except Exception as e:
                repo.update_crawl_run(
                    crawl_run.id,
                    status='failed',
                    error_message=str(e)
                )
                raise
                
        finally:
            db.close()
    
    def _execute_pipeline(
        self, 
        db, 
        repo: KeywordRepositoryV2, 
        crawl_run_id: int
    ) -> Dict[str, Any]:
        """Execute pipeline stages."""
        # Stage 0: Database cleanup
        logger.info("Stage 0: Checking database size and cleaning up if needed")
        max_posts = StorageConfig.DB_MAX_POSTS
        deleted_count = self.storage.cleanup_old_posts(max_posts)
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old posts")
        
        # Stage 1: Fetch posts
        logger.info("Stage 1: Fetching posts from Reddit")
        raw_posts = self.fetcher.fetch_all_configured_subreddits()
        logger.info(f"Fetched {len(raw_posts)} posts")
        
        if not raw_posts:
            return {
                'total_fetched': 0,
                'total_matched': 0,
                'total_saved': 0,
                'duplicates_skipped': 0,
                'old_posts_deleted': deleted_count,
            }
        
        # Stage 2: Optional ad filtering
        if self.intent_filter:
            logger.info("Stage 2: Filtering advertisements")
            posts_after_ad_filter = self.intent_filter.filter_posts(raw_posts)
            logger.info(f"After ad filter: {len(posts_after_ad_filter)} posts")
        else:
            posts_after_ad_filter = raw_posts
        
        # Stage 3: Enhanced keyword filtering with soft-pass mode
        logger.info("Stage 3: Applying enhanced keyword filter")
        logger.info("  Rule: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)")
        logger.info("  Soft-pass: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 LOCATION) AND (weak entity)")
        
        self.keyword_filter.clear_drop_reasons()
        strict_posts, soft_posts, filter_results = self.keyword_filter.filter_posts(posts_after_ad_filter)
        
        total_matched = len(strict_posts) + len(soft_posts)
        total_discarded = len(posts_after_ad_filter) - total_matched
        
        logger.info(f"After keyword filter:")
        logger.info(f"  STRICT: {len(strict_posts)} posts (pending_strict)")
        logger.info(f"  SOFT:   {len(soft_posts)} posts (pending_soft)")
        logger.info(f"  DISCARDED: {total_discarded} posts")
        
        # Stage 4: Log drop reasons for all discarded posts
        logger.info("Stage 4: Logging drop reasons")
        drop_reasons = self.keyword_filter.get_drop_reasons()
        if drop_reasons:
            repo.record_drop_reasons_bulk(drop_reasons, crawl_run_id)
            logger.info(f"Recorded {len(drop_reasons)} drop reasons")
        
        # Stage 5: Deduplicate (separately for strict and soft)
        logger.info("Stage 5: Deduplicating posts")
        unique_strict = self.deduplicator.filter_duplicates(strict_posts)
        unique_soft = self.deduplicator.filter_duplicates(soft_posts)
        
        strict_duplicates = len(strict_posts) - len(unique_strict)
        soft_duplicates = len(soft_posts) - len(unique_soft)
        total_duplicates = strict_duplicates + soft_duplicates
        
        logger.info(f"After deduplication:")
        logger.info(f"  STRICT: {len(unique_strict)} unique (removed {strict_duplicates} duplicates)")
        logger.info(f"  SOFT:   {len(unique_soft)} unique (removed {soft_duplicates} duplicates)")
        
        # Stage 6: Persist to storage
        logger.info("Stage 6: Persisting posts to storage")
        
        # Save strict posts with pending_strict status
        for post in unique_strict:
            post['status'] = 'pending_strict'
        
        # Save soft posts with pending_soft status
        for post in unique_soft:
            post['status'] = 'pending_soft'
        
        saved_strict = self.storage.save_posts(unique_strict)
        saved_soft = self.storage.save_posts(unique_soft)
        total_saved = len(saved_strict) + len(saved_soft)
        
        logger.info(f"Persisted {len(saved_strict)} strict posts, {len(saved_soft)} soft posts")
        
        # Stage 7: Record keyword match info
        logger.info("Stage 7: Recording keyword match transparency data")
        
        # Preserve keyword match info before saving
        keyword_match_map = {}
        for post_dict in unique_strict + unique_soft:
            reddit_post_id = post_dict.get('post_id', '')
            match_info = post_dict.get('_keyword_match')
            if match_info and reddit_post_id:
                keyword_match_map[reddit_post_id] = match_info
        
        # Record matches for saved posts
        # saved_strict and saved_soft now contain dicts with 'id' and 'reddit_post_id'
        post_match_data = []
        for post_data in saved_strict + saved_soft:
            if not isinstance(post_data, dict):
                continue
                
            post_id = post_data.get('id')
            reddit_post_id = post_data.get('reddit_post_id')
            
            if not post_id or not reddit_post_id:
                continue
            
            match_info = keyword_match_map.get(reddit_post_id)
            if match_info:
                post_match_data.append({
                    'post_id': post_id,
                    'reddit_post_id': reddit_post_id,
                    'match_info': match_info
                })
        
        # Record matches (all within same session)
        for data in post_match_data:
            repo.record_post_match(
                post_id=data['post_id'],
                reddit_post_id=data['reddit_post_id'],
                matched_action=data['match_info'].get('matched_action_keywords', []),
                matched_intent_phrases=data['match_info'].get('matched_intent_phrases', []),
                matched_entity=data['match_info'].get('matched_entity_keywords', []),
                matched_location=data['match_info'].get('matched_location_keywords', []),
                crawl_run_id=crawl_run_id
            )
        
        # Stage 8: Record keyword statistics
        logger.info("Stage 8: Recording keyword analytics")
        keyword_stats = self.keyword_filter.get_stats()
        if keyword_stats:
            repo.record_keyword_stats(crawl_run_id, keyword_stats)
            logger.info(f"Recorded stats for {len(keyword_stats)} keywords")
        
        return {
            'total_fetched': len(raw_posts),
            'after_ad_filter': len(posts_after_ad_filter),
            'total_matched': total_matched,
            'strict_matched': len(strict_posts),
            'soft_matched': len(soft_posts),
            'total_discarded': total_discarded,
            'total_saved': total_saved,
            'strict_saved': len(saved_strict),
            'soft_saved': len(saved_soft),
            'duplicates_skipped': total_duplicates,
            'old_posts_deleted': deleted_count,
            'drop_reasons_logged': len(drop_reasons),
        }


