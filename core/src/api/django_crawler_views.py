"""
Django views for crawler management.
"""
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
from src.db.session import get_db
from src.pipeline.crawler_pipeline_v3 import CrawlerPipelineV3
from src.utils.logging import get_logger
import threading
import uuid
from datetime import datetime, timezone

logger = get_logger(__name__)


def run_crawler_async(hours_back: int, db, crawl_run_id: str):
    """
    Run crawler in background thread.
    
    Args:
        hours_back: Number of hours to fetch back
        db: Database session
        crawl_run_id: UUID for this crawl run
    """
    try:
        logger.info(f"Starting crawler run {crawl_run_id} with {hours_back}h time window")
        
        # Create crawl run record
        from src.db.keyword_models import CrawlRun
        crawl_run = CrawlRun(
            id=crawl_run_id,
            started_at=datetime.now(timezone.utc),
            status='running',
            posts_fetched=0,
            posts_matched=0,
            posts_saved=0
        )
        db.add(crawl_run)
        db.commit()
        
        pipeline = CrawlerPipelineV3(enable_ad_filter=True)
        
        # Temporarily modify fetcher to use custom time
        original_fetch_all = pipeline.fetcher.fetch_all_configured_subreddits
        
        def fetch_custom_time():
            """Fetch posts with custom time window"""
            all_posts = []
            from src.config.settings import CrawlerConfig
            
            for subreddit_name in CrawlerConfig.SUBREDDITS:
                try:
                    posts = pipeline.fetcher.fetch_posts_from_subreddit(
                        subreddit_name=subreddit_name,
                        limit=None,
                        sort_by='new',
                        hours_back=hours_back
                    )
                    all_posts.extend(posts)
                    logger.info(f"Fetched {len(posts)} posts from r/{subreddit_name}")
                except Exception as e:
                    logger.error(f"Error fetching from r/{subreddit_name}: {str(e)}")
                    continue
            
            return all_posts
        
        pipeline.fetcher.fetch_all_configured_subreddits = fetch_custom_time
        
        # Run pipeline
        results = pipeline.run()
        
        # Update crawl run with results
        crawl_run.status = 'completed'
        crawl_run.completed_at = datetime.now(timezone.utc)
        crawl_run.posts_fetched = results.get('posts_fetched', 0)
        crawl_run.posts_matched = results.get('posts_passed_filter', 0)
        crawl_run.posts_saved = results.get('posts_saved', 0)
        db.commit()
        
        logger.info(
            f"Crawler completed: {crawl_run.posts_saved} saved, "
            f"{crawl_run.posts_fetched - crawl_run.posts_saved} discarded"
        )
        
    except Exception as e:
        logger.error(f"Crawler failed: {str(e)}", exc_info=True)
        # Update crawl run with error
        try:
            from src.db.keyword_models import CrawlRun
            crawl_run = db.query(CrawlRun).filter(CrawlRun.id == crawl_run_id).first()
            if crawl_run:
                crawl_run.status = 'failed'
                crawl_run.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception as update_error:
            logger.error(f"Failed to update crawl run status: {str(update_error)}")
    finally:
        db.close()


@api_view(['POST'])
def run_crawler(request: Request):
    """
    Professional crawler execution endpoint.
    
    POST /api/crawler/run
    
    Payload:
    {
        "time_window_hours": 12,
        "subreddits": ["Sacramento", "LosAngeles"],  // Optional, uses config if not provided
        "limit_per_subreddit": 200  // Optional
    }
    
    Response:
    {
        "status": "started",
        "crawl_run_id": "uuid",
        "started_at": "ISO_TIMESTAMP",
        "time_window_hours": 12
    }
    """
    try:
        # Get parameters
        time_window_hours = request.data.get('time_window_hours', 12)
        subreddits = request.data.get('subreddits')  # Optional
        limit_per_subreddit = request.data.get('limit_per_subreddit')  # Optional
        
        # Validate time window
        if time_window_hours <= 0:
            return Response(
                {"error": "time_window_hours must be positive"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate crawl run ID
        crawl_run_id = str(uuid.uuid4())
        started_at = datetime.now(timezone.utc)
        
        # Run crawler in background
        db = next(get_db())
        thread = threading.Thread(
            target=run_crawler_async, 
            args=(time_window_hours, db, crawl_run_id)
        )
        thread.daemon = True
        thread.start()
        
        logger.info(
            f"Crawler triggered: run_id={crawl_run_id}, "
            f"time_window={time_window_hours}h"
        )
        
        return Response({
            "status": "started",
            "crawl_run_id": crawl_run_id,
            "started_at": started_at.isoformat(),
            "time_window_hours": time_window_hours,
            "message": f"Crawler started (fetching last {time_window_hours} hours)"
        })
        
    except Exception as e:
        logger.error(f"Failed to trigger crawler: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to trigger crawler: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def trigger_crawler(request: Request):
    """
    Trigger crawler with custom time parameters.
    
    Body:
    {
        "hours_back": 6,  // Optional
        "days_back": 1,   // Optional
        "custom_start": "2024-12-27T10:00:00Z"  // Optional
    }
    """
    try:
        hours_back = request.data.get('hours_back')
        days_back = request.data.get('days_back')
        custom_start = request.data.get('custom_start')
        
        # Calculate hours_back
        if days_back:
            hours_back = days_back * 24
        elif custom_start:
            # Parse custom_start and calculate hours
            from datetime import datetime, timezone
            try:
                start_time = datetime.fromisoformat(custom_start.replace('Z', '+00:00'))
                now = datetime.now(timezone.utc)
                delta = now - start_time
                hours_back = int(delta.total_seconds() / 3600)
            except Exception as e:
                return Response(
                    {"error": f"Invalid custom_start format: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        if not hours_back:
            hours_back = 6  # Default
        
        if hours_back <= 0:
            return Response(
                {"error": "hours_back must be positive"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Run crawler in background
        db = next(get_db())
        thread = threading.Thread(target=run_crawler_async, args=(hours_back, db))
        thread.daemon = True
        thread.start()
        
        return Response({
            "message": f"Crawler started (fetching last {hours_back} hours)",
            "status": "started"
        })
        
    except Exception as e:
        logger.error(f"Failed to trigger crawler: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to trigger crawler: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_crawler_status(request: Request):
    """Get latest crawler run status"""
    try:
        from src.db.keyword_models import CrawlRun
        from sqlalchemy import desc
        
        db = next(get_db())
        latest_run = db.query(CrawlRun).order_by(desc(CrawlRun.started_at)).first()
        
        if not latest_run:
            return Response({
                "status": "no_runs",
                "message": "No crawler runs found"
            })
        
        return Response({
            "status": latest_run.status,
            "crawl_run_id": latest_run.id,
            "started_at": latest_run.started_at.isoformat() if latest_run.started_at else None,
            "completed_at": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
            "posts_fetched": latest_run.posts_fetched,
            "posts_matched": latest_run.posts_matched,
            "posts_saved": latest_run.posts_saved,
        })
    except Exception as e:
        logger.error(f"Failed to get crawler status: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get crawler status: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def apply_runtime_filter(request: Request):
    """
    Apply runtime keyword filter to existing posts.
    
    POST /api/posts/apply-filter
    
    Payload:
    {
        "keywords": ["rent", "moving", "sacramento"]
    }
    
    Response:
    {
        "filtered_post_ids": [123, 456, 789],
        "total_filtered": 3,
        "total_posts": 150
    }
    
    This does NOT modify the database or re-crawl.
    It returns post IDs that match the keywords.
    Frontend hides posts not in this list.
    """
    try:
        keywords = request.data.get('keywords', [])
        
        if not keywords:
            return Response(
                {"error": "keywords array is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Normalize keywords
        normalized_keywords = [kw.strip().lower() for kw in keywords if kw.strip()]
        
        if not normalized_keywords:
            return Response(
                {"error": "No valid keywords provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Query all posts
        from src.db.models import Post
        db = next(get_db())
        
        try:
            all_posts = db.query(Post).all()
            matched_post_ids = []
            
            # Filter posts client-side
            for post in all_posts:
                text = f"{post.title or ''} {post.body or ''}".lower()
                
                # Check if any keyword matches
                if any(keyword in text for keyword in normalized_keywords):
                    matched_post_ids.append(post.id)
            
            logger.info(
                f"Runtime filter applied: {len(matched_post_ids)}/{len(all_posts)} posts matched "
                f"keywords: {normalized_keywords}"
            )
            
            return Response({
                "filtered_post_ids": matched_post_ids,
                "total_filtered": len(matched_post_ids),
                "total_posts": len(all_posts),
                "keywords_used": normalized_keywords
            })
            
        finally:
            db.close()
        
    except Exception as e:
        logger.error(f"Failed to apply runtime filter: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to apply runtime filter: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


