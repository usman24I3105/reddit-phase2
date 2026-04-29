"""
FastAPI routes for crawler management.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.pipeline.crawler_pipeline_v3 import CrawlerPipelineV3
from src.utils.logging import get_logger
import threading

logger = get_logger(__name__)

router = APIRouter(prefix="/api/crawler", tags=["crawler"])


class CrawlerRequest(BaseModel):
    """Request model for triggering crawler"""
    hours_back: Optional[int] = 6  # Default 6 hours
    days_back: Optional[int] = None  # Alternative to hours
    custom_start: Optional[str] = None  # ISO format datetime string


class CrawlerResponse(BaseModel):
    """Response model for crawler trigger"""
    message: str
    crawl_run_id: Optional[int] = None
    status: str


def run_crawler_async(hours_back: int, db: Session):
    """Run crawler in background thread"""
    try:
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
                except Exception as e:
                    logger.error(f"Error fetching from r/{subreddit_name}: {str(e)}")
                    continue
            
            return all_posts
        
        pipeline.fetcher.fetch_all_configured_subreddits = fetch_custom_time
        
        # Run pipeline
        results = pipeline.run()
        logger.info(f"Crawler completed: {results}")
        
    except Exception as e:
        logger.error(f"Crawler failed: {str(e)}", exc_info=True)


@router.post("/trigger", response_model=CrawlerResponse)
async def trigger_crawler(
    request: CrawlerRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Trigger crawler with custom time parameters.
    
    Args:
        request: Crawler configuration (hours_back, days_back, or custom_start)
        background_tasks: FastAPI background tasks
        db: Database session
    
    Returns:
        Response with crawl status
    """
    try:
        # Calculate hours_back
        hours_back = request.hours_back
        if request.days_back:
            hours_back = request.days_back * 24
        elif request.custom_start:
            # Parse custom_start and calculate hours
            from datetime import datetime, timezone
            try:
                start_time = datetime.fromisoformat(request.custom_start.replace('Z', '+00:00'))
                now = datetime.now(timezone.utc)
                delta = now - start_time
                hours_back = int(delta.total_seconds() / 3600)
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid custom_start format: {str(e)}"
                )
        
        if hours_back <= 0:
            raise HTTPException(
                status_code=400,
                detail="hours_back must be positive"
            )
        
        # Run crawler in background
        background_tasks.add_task(run_crawler_async, hours_back, db)
        
        return CrawlerResponse(
            message=f"Crawler started (fetching last {hours_back} hours)",
            status="started"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to trigger crawler: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to trigger crawler: {str(e)}"
        )


@router.get("/status")
async def get_crawler_status(db: Session = Depends(get_db)):
    """Get latest crawler run status"""
    from src.db.keyword_models import CrawlRun
    from sqlalchemy import desc
    
    latest_run = db.query(CrawlRun).order_by(desc(CrawlRun.started_at)).first()
    
    if not latest_run:
        return {
            "status": "no_runs",
            "message": "No crawler runs found"
        }
    
    return {
        "status": latest_run.status,
        "crawl_run_id": latest_run.id,
        "started_at": latest_run.started_at.isoformat() if latest_run.started_at else None,
        "completed_at": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
        "posts_fetched": latest_run.posts_fetched,
        "posts_matched": latest_run.posts_matched,
        "posts_saved": latest_run.posts_saved,
    }

