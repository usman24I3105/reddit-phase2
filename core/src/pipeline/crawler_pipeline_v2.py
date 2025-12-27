"""
Enhanced crawler pipeline with high-precision keyword filtering.

Pipeline stages:
1. Fetch posts from Reddit
2. Normalize text
3. Apply keyword filter (ACTION + ENTITY + LOCATION)
4. Deduplicate
5. Persist to database
6. Record keyword match info for transparency
7. Update analytics

Matching Rule: Post passes ONLY IF:
- (≥1 ACTION keyword) AND
- (≥1 ENTITY keyword) AND
- (≥1 LOCATION keyword)

Quality over quantity: 20 perfect posts > 7000 noisy posts.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from ..reddit.fetcher import RedditFetcher
from ..filters.keyword_filter_v2 import KeywordFilterV2, FilterResult
from ..filters.intent_filter import IntentFilter
from ..deduplication.deduplicator import Deduplicator
from ..storage.factory import get_storage_backend
from ..config.settings import StorageConfig
from ..db.session import SessionLocal
from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
from ..utils.logging import get_logger
from ..utils.exceptions import CrawlerException

logger = get_logger(__name__)


class CrawlerPipelineV2:
    """
    Enhanced pipeline with high-precision keyword filtering.
    
    Key features:
    - Category-based keyword matching (ACTION + ENTITY + LOCATION)
    - Short-circuit evaluation for efficiency
    - Stores matched keywords for each post (transparency)
    - Records analytics per crawl run
    """
    
    def __init__(self, client_id: str = 'default', enable_ad_filter: bool = True):
        """
        Initialize the pipeline with all components.
        
        Args:
            client_id: Client identifier for keyword isolation
            enable_ad_filter: Whether to also filter out advertisements
        """
        self.client_id = client_id
        self.enable_ad_filter = enable_ad_filter
        
        # Initialize fetcher
        self.fetcher = RedditFetcher()
        
        # Initialize keyword filter from database
        db = SessionLocal()
        try:
            self.keyword_filter = KeywordFilterV2.from_database(db, client_id=client_id)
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
        
        # Initialize deduplicator with existing posts
        existing_post_ids = self.storage.get_existing_post_ids()
        existing_permalinks = self.storage.get_existing_permalinks()
        self.deduplicator = Deduplicator(existing_post_ids, existing_permalinks)
        
        logger.info(f"CrawlerPipelineV2 initialized (client_id={client_id}, ad_filter={enable_ad_filter})")
    
    def run(self) -> Dict[str, Any]:
        """
        Execute the full pipeline with keyword filtering.
        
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
                    total_matched=result['total_matched'],
                    total_saved=result['total_saved'],
                    duplicates_skipped=result['duplicates_skipped']
                )
                
                logger.info(f"Crawl run {crawl_run.id} completed successfully")
                result['crawl_run_id'] = crawl_run.id
                return result
                
            except Exception as e:
                # Mark crawl run as failed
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
        """
        Execute pipeline stages.
        
        Args:
            db: Database session
            repo: Keyword repository
            crawl_run_id: ID of current crawl run
        
        Returns:
            Dictionary with results
        """
        # Stage 0: Database cleanup
        logger.info("Stage 0: Checking database size and cleaning up if needed")
        max_posts = StorageConfig.DB_MAX_POSTS
        deleted_count = self.storage.cleanup_old_posts(max_posts)
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old posts")
        
        # Stage 1: Fetch posts from Reddit
        logger.info("Stage 1: Fetching posts from Reddit")
        raw_posts = self.fetcher.fetch_all_configured_subreddits()
        logger.info(f"Fetched {len(raw_posts)} posts")
        
        if not raw_posts:
            logger.warning("No posts fetched, pipeline ending early")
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
        
        # Stage 3: HIGH-PRECISION KEYWORD FILTERING
        # This is the critical stage that enforces (ACTION + ENTITY + LOCATION)
        logger.info("Stage 3: Applying high-precision keyword filter")
        logger.info("  Rule: (≥1 ACTION) AND (≥1 ENTITY) AND (≥1 LOCATION)")
        
        self.keyword_filter.reset_stats()
        filtered_posts, filter_results = self.keyword_filter.filter_posts(posts_after_ad_filter)
        
        logger.info(f"After keyword filter: {len(filtered_posts)}/{len(posts_after_ad_filter)} posts matched")
        
        # Log rejection summary
        rejection_reasons = {}
        for result in filter_results:
            if not result.matched:
                reason = result.rejection_reason
                rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
        
        if rejection_reasons:
            logger.info("Rejection summary:")
            for reason, count in sorted(rejection_reasons.items(), key=lambda x: -x[1]):
                logger.info(f"  {reason}: {count} posts")
        
        # Stage 4: Deduplicate
        logger.info("Stage 4: Deduplicating posts")
        unique_posts = self.deduplicator.filter_duplicates(filtered_posts)
        duplicates_skipped = len(filtered_posts) - len(unique_posts)
        logger.info(f"After deduplication: {len(unique_posts)} unique posts")
        
        # Stage 5: Persist to storage
        logger.info("Stage 5: Persisting posts to storage")
        
        # Preserve keyword match info before saving (posts become model objects after save)
        keyword_match_map = {}
        for post_dict in unique_posts:
            reddit_post_id = post_dict.get('post_id', '')
            match_info = post_dict.get('_keyword_match')
            if match_info and reddit_post_id:
                keyword_match_map[reddit_post_id] = match_info
        
        saved_posts = self.storage.save_posts(unique_posts)
        logger.info(f"Persisted {len(saved_posts)} posts")
        
        # Stage 6: Record keyword match info for each saved post
        logger.info("Stage 6: Recording keyword match transparency data")
        for post_obj in saved_posts:
            # Handle both dict and model object
            if hasattr(post_obj, 'reddit_post_id'):
                reddit_post_id = post_obj.reddit_post_id
                post_id = post_obj.id
            elif isinstance(post_obj, dict):
                reddit_post_id = post_obj.get('post_id', '')
                post_id = post_obj.get('id')
            else:
                continue
            
            match_info = keyword_match_map.get(reddit_post_id)
            if match_info and post_id:
                repo.record_post_match(
                    post_id=post_id,
                    reddit_post_id=reddit_post_id,
                    matched_action=match_info.get('matched_action_keywords', []),
                    matched_entity=match_info.get('matched_entity_keywords', []),
                    matched_location=match_info.get('matched_location_keywords', []),
                    crawl_run_id=crawl_run_id
                )
        
        # Stage 7: Record keyword statistics
        logger.info("Stage 7: Recording keyword analytics")
        keyword_stats = self.keyword_filter.get_stats()
        if keyword_stats:
            repo.record_keyword_stats(crawl_run_id, keyword_stats)
            logger.info(f"Recorded stats for {len(keyword_stats)} keywords")
        
        return {
            'total_fetched': len(raw_posts),
            'after_ad_filter': len(posts_after_ad_filter),
            'total_matched': len(filtered_posts),
            'total_saved': len(saved_posts),
            'duplicates_skipped': duplicates_skipped,
            'old_posts_deleted': deleted_count,
        }
    
    def run_with_custom_keywords(
        self,
        action_keywords: set,
        entity_keywords: set,
        location_keywords: set
    ) -> Dict[str, Any]:
        """
        Run pipeline with custom keywords (for testing).
        
        Args:
            action_keywords: Custom ACTION keywords
            entity_keywords: Custom ENTITY keywords
            location_keywords: Custom LOCATION keywords
        
        Returns:
            Pipeline results
        """
        # Replace filter with custom keywords
        self.keyword_filter = KeywordFilterV2(
            action_keywords=action_keywords,
            entity_keywords=entity_keywords,
            location_keywords=location_keywords,
            client_id=self.client_id
        )
        
        return self.run()
    
    def reload_keywords(self) -> None:
        """Reload keywords from database."""
        db = SessionLocal()
        try:
            self.keyword_filter.reload_from_database(db)
        finally:
            db.close()


def get_pipeline(
    client_id: str = 'default', 
    enable_ad_filter: bool = True
) -> CrawlerPipelineV2:
    """
    Factory function to create pipeline instance.
    
    Args:
        client_id: Client identifier
        enable_ad_filter: Whether to filter advertisements
    
    Returns:
        Configured CrawlerPipelineV2 instance
    """
    return CrawlerPipelineV2(client_id=client_id, enable_ad_filter=enable_ad_filter)

