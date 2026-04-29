import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from ..reddit.rapidapi_fetcher import RapidAPIFetcher
from ..filters.keyword_filter_v3 import KeywordFilterV3, PostStatus
from ..filters.intent_filter import IntentFilter
from ..scoring.scoring_engine import ScoringEngine, PostScore
from ..deduplication.deduplicator import Deduplicator
from ..storage.factory import get_storage_backend
from ..config.settings import StorageConfig, FilterConfig
from ..db.session import SessionLocal
from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
from ..utils.logging import get_logger
from ..utils.exceptions import CrawlerException

logger = get_logger(__name__)


class CrawlerPipelineV4:
    DEFAULT_MIN_SCORE = getattr(FilterConfig, 'MIN_RELEVANCE_SCORE', 25)
    
    def __init__(
        self, 
        client_id: str = 'default', 
        enable_ad_filter: bool = True,
        min_score: float = DEFAULT_MIN_SCORE
    ):
        self.client_id = client_id
        self.enable_ad_filter = enable_ad_filter
        self.min_score = min_score
        
        self.fetcher = RapidAPIFetcher()
        
        db = SessionLocal()
        try:
            self.keyword_filter = KeywordFilterV3.from_database(db, client_id=client_id)
            self.keyword_repo = KeywordRepositoryV2(db)
            
            self.scoring_engine = ScoringEngine.from_database(
                db, client_id=client_id, min_score=min_score, enable_ai=True
            )
            
            counts = self.keyword_repo.get_keyword_counts(client_id=client_id)
            logger.info(
                f"Loaded ALL keywords from database: "
                f"{counts.get('action', 0)} ACTION, "
                f"{counts.get('intent_phrase', 0)} INTENT_PHRASE, "
                f"{counts.get('entity', 0)} ENTITY, "
                f"{counts.get('location', 0)} LOCATION "
                f"(Total: {counts.get('total', 0)} keywords)"
            )
        finally:
            db.close()
        
        if enable_ad_filter:
            self.intent_filter = IntentFilter()
        else:
            self.intent_filter = None
        
        self.storage = get_storage_backend()
        
        existing_post_ids = self.storage.get_existing_post_ids()
        existing_permalinks = self.storage.get_existing_permalinks()
        self.deduplicator = Deduplicator(existing_post_ids, existing_permalinks)
        
        logger.info(
            f"CrawlerPipelineV4 initialized "
            f"(client_id={client_id}, ad_filter={enable_ad_filter}, min_score={min_score})"
        )
    
    def run(self, hours_back: int = 12) -> Dict[str, Any]:
        db = SessionLocal()
        try:
            repo = KeywordRepositoryV2(db)
            
            crawl_run = repo.create_crawl_run(hours_back=hours_back, min_score=self.min_score)
            logger.info(f"Starting crawl run {crawl_run.id} (hours_back={hours_back}, min_score={self.min_score})")
            
            try:
                result = self._execute_pipeline(db, repo, crawl_run.id, hours_back=hours_back)
                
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
        crawl_run_id: int,
        hours_back: int = 12
    ) -> Dict[str, Any]:
        logger.info("Stage 0: Checking database size and cleaning up if needed")
        max_posts = StorageConfig.DB_MAX_POSTS
        deleted_count = self.storage.cleanup_old_posts(max_posts)
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old posts")
        
        logger.info(f"Stage 1: Fetching posts from Reddit (last {hours_back} hours, parallel)")
        raw_posts = self.fetcher.fetch_all_configured_subreddits(hours_back=hours_back, max_workers=16)
        logger.info(f"Fetched {len(raw_posts)} posts")
        
        if not raw_posts:
            return {
                'total_fetched': 0,
                'total_matched': 0,
                'total_scored': 0,
                'total_saved': 0,
                'duplicates_skipped': 0,
                'old_posts_deleted': deleted_count,
            }
        
        if self.intent_filter:
            logger.info("Stage 2: Filtering advertisements")
            posts_after_ad_filter = self.intent_filter.filter_posts(raw_posts)
            logger.info(f"After ad filter: {len(posts_after_ad_filter)} posts")
        else:
            posts_after_ad_filter = raw_posts
        
        logger.info("Stage 3: Applying enhanced keyword filter")
        logger.info("  Rule: (>=1 ACTION OR >=1 INTENT_PHRASE) AND (>=1 ENTITY) AND (>=1 LOCATION)")
        
        self.keyword_filter.clear_drop_reasons()
        strict_posts, soft_posts, filter_results = self.keyword_filter.filter_posts(posts_after_ad_filter)
        
        total_matched = len(strict_posts) + len(soft_posts)
        total_discarded_filter = len(posts_after_ad_filter) - total_matched
        
        logger.info(f"After keyword filter:")
        logger.info(f"  STRICT: {len(strict_posts)} posts (pending_strict)")
        logger.info(f"  SOFT:   {len(soft_posts)} posts (pending_soft)")
        logger.info(f"  DISCARDED: {total_discarded_filter} posts")
        
        logger.info("Stage 4: Logging drop reasons for keyword filter")
        drop_reasons = self.keyword_filter.get_drop_reasons()
        if drop_reasons:
            repo.record_drop_reasons_bulk(drop_reasons, crawl_run_id)
            logger.info(f"Recorded {len(drop_reasons)} drop reasons")
        
        logger.info(f"Stage 5: Scoring posts with AI analysis (min_score={self.min_score})")
        
        all_matched_posts = strict_posts + soft_posts
        
        from ..db.keyword_models import KeywordCategory
        keywords_context = {
            'action': list(repo.get_normalized_keywords_by_category(KeywordCategory.ACTION, client_id=self.client_id, active_only=True))[:20],
            'intent': list(repo.get_normalized_keywords_by_category(KeywordCategory.INTENT_PHRASE, client_id=self.client_id, active_only=True))[:20],
            'entity': list(repo.get_normalized_keywords_by_category(KeywordCategory.ENTITY, client_id=self.client_id, active_only=True))[:20],
            'location': list(repo.get_normalized_keywords_by_category(KeywordCategory.LOCATION, client_id=self.client_id, active_only=True))[:20],
        }
        
        scored_posts = []
        rejected_by_score = []
        
        for i, post in enumerate(all_matched_posts):
            if (i + 1) % 10 == 0:
                logger.info(f"Scoring post {i + 1}/{len(all_matched_posts)}...")
            
            is_qualified, score = self.scoring_engine.is_high_quality_lead(post, keywords_context)
            
            if is_qualified:
                post['relevance_score'] = int(score.total_score)
                post['matched_keywords'] = {
                    'intent': score.matched_intent_keywords[:5],
                    'entity': score.matched_entity_keywords[:3],
                    'location': score.matched_location_keywords[:3],
                    'score_breakdown': {
                        'intent': round(score.intent_score, 1),
                        'entity': round(score.entity_score, 1),
                        'location': round(score.location_score, 1),
                        'engagement': round(score.engagement_score, 1),
                        'freshness': round(score.freshness_score, 1),
                        'ai_score': round(score.ai_score, 1) if score.ai_score else 0.0,
                    }
                }
                if score.ai_analysis:
                    post['ai_analysis'] = score.ai_analysis
                    post['ai_recommendation'] = score.ai_analysis.get('recommendation', 'not_interesting')
                scored_posts.append(post)
            else:
                rejected_by_score.append({
                    'post': post,
                    'score': score.total_score,
                    'reason': f"Score {score.total_score:.1f} < min_score {self.min_score}"
                })
        
        score_distribution = self._get_score_distribution(scored_posts)
        logger.info(f"After scoring (min_score={self.min_score}):")
        logger.info(f"  QUALIFIED: {len(scored_posts)} posts")
        logger.info(f"  REJECTED BY SCORE: {len(rejected_by_score)} posts")
        logger.info(f"  Score distribution: {score_distribution}")
        
        logger.info("Stage 6: Deduplicating posts")
        unique_posts = self.deduplicator.filter_duplicates(scored_posts)
        duplicates = len(scored_posts) - len(unique_posts)
        logger.info(f"After deduplication: {len(unique_posts)} unique (removed {duplicates} duplicates)")
        
        logger.info("Stage 7: Persisting posts to storage")
        
        for post in unique_posts:
            post['status'] = 'pending'
            post['crawl_run_id'] = crawl_run_id
        
        saved_posts = self.storage.save_posts(unique_posts)
        total_saved = len(saved_posts)
        
        logger.info(f"Persisted {total_saved} high-quality posts to database")
        
        logger.info("Stage 8: Recording keyword match transparency data")
        
        keyword_match_map = {}
        for post_dict in unique_posts:
            reddit_post_id = post_dict.get('post_id', '')
            match_info = post_dict.get('_keyword_match')
            if match_info and reddit_post_id:
                keyword_match_map[reddit_post_id] = match_info
        
        post_match_data = []
        for post_data in saved_posts:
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
        
        logger.info("Stage 9: Recording keyword analytics")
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
            'total_discarded_filter': total_discarded_filter,
            'total_scored': len(scored_posts),
            'rejected_by_score': len(rejected_by_score),
            'total_saved': total_saved,
            'duplicates_skipped': duplicates,
            'old_posts_deleted': deleted_count,
            'drop_reasons_logged': len(drop_reasons),
            'score_distribution': score_distribution,
            'min_score_threshold': self.min_score,
        }
    
    def _get_score_distribution(self, posts: List[Dict[str, Any]]) -> Dict[str, int]:
        distribution = {
            'excellent_80_100': 0,
            'good_60_79': 0,
            'moderate_40_59': 0,
            'low_25_39': 0,
        }
        
        for post in posts:
            score = post.get('relevance_score', 0)
            
            if score >= 80:
                distribution['excellent_80_100'] += 1
            elif score >= 60:
                distribution['good_60_79'] += 1
            elif score >= 40:
                distribution['moderate_40_59'] += 1
            else:
                distribution['low_25_39'] += 1
        
        return distribution


def run_scored_crawler(hours_back: int = 12, min_score: float = 25) -> Dict[str, Any]:
    pipeline = CrawlerPipelineV4(min_score=min_score)
    return pipeline.run(hours_back=hours_back)

