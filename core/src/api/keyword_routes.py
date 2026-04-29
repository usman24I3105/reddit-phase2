"""
FastAPI routes for keyword management and analytics.

Endpoints:
- GET /analytics/keywords - Get keyword performance analytics
- GET /keywords - List all keywords
- POST /keywords - Create new keyword
- PATCH /keywords/{id} - Update keyword
- DELETE /keywords/{id} - Delete keyword
- POST /keywords/reload - Reload keywords from database
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.db.keyword_models import KeywordV2, KeywordCategory, CrawlRun, PostKeywordMatch
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/keywords", tags=["keywords"])
analytics_router = APIRouter(prefix="/api/analytics", tags=["analytics"])


# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────────────────────────────────

class KeywordResponse(BaseModel):
    """Keyword response model"""
    id: int
    keyword: str
    normalized_keyword: str
    category: str
    active: bool
    priority: int
    client_id: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]

    class Config:
        from_attributes = True


class KeywordCreateRequest(BaseModel):
    """Request model for creating a keyword"""
    keyword: str
    category: str  # ACTION, ENTITY, or LOCATION
    active: bool = True
    priority: int = 1
    client_id: str = 'default'


class KeywordUpdateRequest(BaseModel):
    """Request model for updating a keyword"""
    active: Optional[bool] = None
    priority: Optional[int] = None


class KeywordAnalyticsResponse(BaseModel):
    """Keyword analytics response"""
    keyword: str
    category: str
    matched: int
    kept: int


class KeywordCountsResponse(BaseModel):
    """Keyword counts by category"""
    action: int
    entity: int
    location: int
    total: int


class CrawlRunResponse(BaseModel):
    """Crawl run response model"""
    id: int
    started_at: Optional[str]
    completed_at: Optional[str]
    status: str
    total_fetched: int
    total_matched: int
    total_saved: int
    duplicates_skipped: int
    error_message: Optional[str]

    class Config:
        from_attributes = True


class PostMatchResponse(BaseModel):
    """Post keyword match response"""
    post_id: int
    reddit_post_id: Optional[str]
    matched_action_keywords: List[str]
    matched_intent_phrases: List[str]
    matched_entity_keywords: List[str]
    matched_location_keywords: List[str]
    match_summary: Optional[str]
    matched_at: Optional[str]

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# KEYWORD CRUD ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("", response_model=List[KeywordResponse])
async def list_keywords(
    category: Optional[str] = Query(None, description="Filter by category (ACTION, ENTITY, LOCATION)"),
    active_only: bool = Query(True, description="Only return active keywords"),
    client_id: str = Query('default', description="Client identifier"),
    limit: int = Query(1000, ge=1, le=10000, description="Maximum keywords to return"),
    db: Session = Depends(get_db)
):
    """
    List all keywords with optional filtering.
    """
    try:
        query = db.query(KeywordV2).filter(KeywordV2.client_id == client_id)
        
        if category:
            try:
                cat = KeywordCategory(category.upper())
                query = query.filter(KeywordV2.category == cat)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid category: {category}. Must be ACTION, ENTITY, or LOCATION"
                )
        
        if active_only:
            query = query.filter(KeywordV2.active == True)
        
        keywords = query.limit(limit).all()
        
        return [
            KeywordResponse(
                id=kw.id,
                keyword=kw.keyword,
                normalized_keyword=kw.normalized_keyword,
                category=kw.category.value,
                active=kw.active,
                priority=kw.priority,
                client_id=kw.client_id,
                created_at=kw.created_at.isoformat() if kw.created_at else None,
                updated_at=kw.updated_at.isoformat() if kw.updated_at else None
            )
            for kw in keywords
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing keywords: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list keywords: {str(e)}"
        )


@router.get("/counts", response_model=KeywordCountsResponse)
async def get_keyword_counts(
    client_id: str = Query('default', description="Client identifier"),
    db: Session = Depends(get_db)
):
    """
    Get keyword counts by category.
    """
    try:
        repo = KeywordRepositoryV2(db)
        counts = repo.get_keyword_counts(client_id=client_id)
        
        return KeywordCountsResponse(
            action=counts.get('action', 0),
            entity=counts.get('entity', 0),
            location=counts.get('location', 0),
            total=counts.get('total', 0)
        )
        
    except Exception as e:
        logger.error(f"Error getting keyword counts: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get keyword counts: {str(e)}"
        )


@router.post("", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
async def create_keyword(
    request: KeywordCreateRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new keyword.
    """
    try:
        # Validate category
        try:
            category = KeywordCategory(request.category.upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {request.category}. Must be ACTION, ENTITY, or LOCATION"
            )
        
        repo = KeywordRepositoryV2(db)
        keyword = repo.create_keyword(
            keyword=request.keyword,
            category=category,
            client_id=request.client_id,
            active=request.active,
            priority=request.priority
        )
        
        if not keyword:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Keyword already exists or invalid"
            )
        
        return KeywordResponse(
            id=keyword.id,
            keyword=keyword.keyword,
            normalized_keyword=keyword.normalized_keyword,
            category=keyword.category.value,
            active=keyword.active,
            priority=keyword.priority,
            client_id=keyword.client_id,
            created_at=keyword.created_at.isoformat() if keyword.created_at else None,
            updated_at=keyword.updated_at.isoformat() if keyword.updated_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating keyword: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create keyword: {str(e)}"
        )


@router.patch("/{keyword_id}", response_model=KeywordResponse)
async def update_keyword(
    keyword_id: int,
    request: KeywordUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Update a keyword's active status or priority.
    """
    try:
        repo = KeywordRepositoryV2(db)
        keyword = repo.update_keyword(
            keyword_id=keyword_id,
            active=request.active,
            priority=request.priority
        )
        
        if not keyword:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Keyword not found"
            )
        
        return KeywordResponse(
            id=keyword.id,
            keyword=keyword.keyword,
            normalized_keyword=keyword.normalized_keyword,
            category=keyword.category.value,
            active=keyword.active,
            priority=keyword.priority,
            client_id=keyword.client_id,
            created_at=keyword.created_at.isoformat() if keyword.created_at else None,
            updated_at=keyword.updated_at.isoformat() if keyword.updated_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating keyword: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update keyword: {str(e)}"
        )


@router.delete("/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_keyword(
    keyword_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a keyword.
    """
    try:
        repo = KeywordRepositoryV2(db)
        success = repo.delete_keyword(keyword_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Keyword not found"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting keyword: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete keyword: {str(e)}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@analytics_router.get("/keywords")
async def get_keyword_analytics(
    client_id: str = Query('default', description="Client identifier"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum keywords to return"),
    db: Session = Depends(get_db)
):
    """
    Get keyword performance analytics.
    
    Returns aggregated statistics for each keyword:
    - matched: Total posts this keyword matched
    - kept: Posts that passed full filtering (all 3 categories)
    
    Example response:
    {
        "rent": {"category": "ACTION", "matched": 120, "kept": 9},
        "sacramento": {"category": "LOCATION", "matched": 80, "kept": 12}
    }
    """
    try:
        repo = KeywordRepositoryV2(db)
        analytics = repo.get_keyword_analytics(client_id=client_id, limit=limit)
        
        return analytics
        
    except Exception as e:
        logger.error(f"Error getting keyword analytics: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get keyword analytics: {str(e)}"
        )


@analytics_router.get("/crawl-runs", response_model=List[CrawlRunResponse])
async def get_crawl_runs(
    limit: int = Query(10, ge=1, le=100, description="Maximum runs to return"),
    db: Session = Depends(get_db)
):
    """
    Get recent crawl run history.
    """
    try:
        repo = KeywordRepositoryV2(db)
        runs = repo.get_recent_crawl_runs(limit=limit)
        
        return [
            CrawlRunResponse(
                id=run.id,
                started_at=run.started_at.isoformat() if run.started_at else None,
                completed_at=run.completed_at.isoformat() if run.completed_at else None,
                status=run.status,
                total_fetched=run.total_fetched,
                total_matched=run.total_matched,
                total_saved=run.total_saved,
                duplicates_skipped=run.duplicates_skipped,
                error_message=run.error_message
            )
            for run in runs
        ]
        
    except Exception as e:
        logger.error(f"Error getting crawl runs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get crawl runs: {str(e)}"
        )


@analytics_router.get("/crawl-runs/{run_id}/keywords")
async def get_crawl_run_keywords(
    run_id: int,
    db: Session = Depends(get_db)
):
    """
    Get keyword analytics for a specific crawl run.
    """
    try:
        repo = KeywordRepositoryV2(db)
        analytics = repo.get_keyword_analytics_by_run(run_id)
        
        if not analytics:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Crawl run not found or has no keyword stats"
            )
        
        return analytics
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting crawl run keywords: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get crawl run keywords: {str(e)}"
        )


@analytics_router.get("/posts/{post_id}/keywords", response_model=PostMatchResponse)
async def get_post_keywords(
    post_id: int,
    db: Session = Depends(get_db)
):
    """
    Get matched keywords for a specific post.
    
    Shows exactly why this post was kept:
    - matched_action_keywords
    - matched_entity_keywords  
    - matched_location_keywords
    - match_summary (e.g., "rent + apartment + Sacramento")
    """
    try:
        repo = KeywordRepositoryV2(db)
        match = repo.get_post_match(post_id)
        
        if not match:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No keyword match info for this post"
            )
        
        return PostMatchResponse(
            post_id=match.post_id,
            reddit_post_id=match.reddit_post_id,
            matched_action_keywords=match.matched_action_keywords or [],
            matched_intent_phrases=match.matched_intent_phrases or [],
            matched_entity_keywords=match.matched_entity_keywords or [],
            matched_location_keywords=match.matched_location_keywords or [],
            match_summary=match.match_summary,
            matched_at=match.matched_at.isoformat() if match.matched_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting post keywords: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get post keywords: {str(e)}"
        )


@router.post("/seed", status_code=status.HTTP_200_OK)
async def seed_keywords_endpoint(
    client_id: str = Query('default', description="Client identifier"),
    db: Session = Depends(get_db)
):
    """
    Seed default keywords into the database.
    
    This will add ACTION, ENTITY, and LOCATION keywords
    for California real estate filtering.
    """
    try:
        from src.keywords.seed_keywords import seed_keywords, get_default_locations, ACTION_KEYWORDS, ENTITY_KEYWORDS
        from src.db.keyword_models import KeywordCategory
        
        repo = KeywordRepositoryV2(db)
        
        # Prepare keywords
        action_tuples = [(kw, KeywordCategory.ACTION) for kw in ACTION_KEYWORDS]
        entity_tuples = [(kw, KeywordCategory.ENTITY) for kw in ENTITY_KEYWORDS]
        location_tuples = [(loc, KeywordCategory.LOCATION) for loc in get_default_locations()]
        
        all_keywords = action_tuples + entity_tuples + location_tuples
        
        # Create in bulk
        created = repo.create_keywords_bulk(all_keywords, client_id=client_id)
        
        # Get final counts
        counts = repo.get_keyword_counts(client_id=client_id)
        
        return {
            "message": f"Seeded {created} new keywords",
            "counts": counts
        }
        
    except Exception as e:
        logger.error(f"Error seeding keywords: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to seed keywords: {str(e)}"
        )


