"""
Django views for keyword analytics.
"""
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
from src.db.session import get_db
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
from src.utils.logging import get_logger

logger = get_logger(__name__)


@api_view(['GET'])
def get_post_keywords(request: Request, post_id: int):
    """
    Get matched keywords for a specific post.
    
    Shows exactly why this post was kept:
    - matched_action_keywords
    - matched_intent_phrases
    - matched_entity_keywords
    - matched_location_keywords
    - match_summary (e.g., "rent + apartment + Sacramento")
    
    Returns empty arrays if no match data exists (not 404).
    """
    try:
        db = next(get_db())
        repo = KeywordRepositoryV2(db)
        match = repo.get_post_match(post_id)
        
        if not match:
            # Return empty data instead of 404 - posts may not have keyword data
            return Response({
                "post_id": post_id,
                "reddit_post_id": None,
                "matched_action_keywords": [],
                "matched_intent_phrases": [],
                "matched_entity_keywords": [],
                "matched_location_keywords": [],
                "match_summary": None,
                "matched_at": None
            })
        
        return Response({
            "post_id": match.post_id,
            "reddit_post_id": match.reddit_post_id,
            "matched_action_keywords": match.matched_action_keywords or [],
            "matched_intent_phrases": match.matched_intent_phrases or [],
            "matched_entity_keywords": match.matched_entity_keywords or [],
            "matched_location_keywords": match.matched_location_keywords or [],
            "match_summary": match.match_summary,
            "matched_at": match.matched_at.isoformat() if match.matched_at else None
        })
        
    except Exception as e:
        logger.error(f"Error getting post keywords: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get post keywords: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()

