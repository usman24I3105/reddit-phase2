"""
Enhanced keyword filter with soft-pass mode and drop-reason logging.

Matching Rule: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)

Features:
- INTENT_PHRASE fallback for posts without explicit ACTION keywords
- Soft-pass mode: pending_strict (full match) vs pending_soft (weak entity)
- Drop-reason logging for all discarded posts
- Subreddit-based location inference
- Expanded safe ENTITY keywords
"""
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from ..keywords.aho_corasick_matcher import AhoCorasickMatcher, CategoryMatchResult, KeywordCategory
from ..keywords.text_normalizer import normalize_text
from ..keywords.subreddit_location_mapper import get_location_from_subreddit, is_california_subreddit
from ..utils.logging import get_logger

logger = get_logger(__name__)


class PostStatus(str, Enum):
    """Post status after filtering"""
    PENDING_STRICT = "pending_strict"  # Full match: (ACTION|INTENT) + ENTITY + LOCATION
    PENDING_SOFT = "pending_soft"      # Soft match: (ACTION|INTENT) + LOCATION, weak entity
    DISCARDED = "discarded"             # Failed filtering


class DropReasonCode(str, Enum):
    """Drop reason codes for analytics"""
    NO_ACTION_OR_INTENT = "NO_ACTION_OR_INTENT"
    NO_ENTITY = "NO_ENTITY"
    NO_LOCATION = "NO_LOCATION"
    OUTSIDE_CALIFORNIA = "OUTSIDE_CALIFORNIA"


@dataclass
class FilterResultV3:
    """
    Enhanced filter result with soft-pass mode support.
    """
    status: PostStatus
    matched_action: List[str] = field(default_factory=list)
    matched_intent_phrases: List[str] = field(default_factory=list)
    matched_entity: List[str] = field(default_factory=list)
    matched_location: List[str] = field(default_factory=list)
    inferred_location_from_subreddit: Optional[str] = None
    match_summary: str = ""
    failed_reasons: List[str] = field(default_factory=list)
    
    @property
    def matched(self) -> bool:
        """True if post passed (strict or soft)"""
        return self.status in (PostStatus.PENDING_STRICT, PostStatus.PENDING_SOFT)
    
    def to_dict(self) -> dict:
        return {
            'status': self.status.value,
            'matched': self.matched,
            'matched_action_keywords': self.matched_action,
            'matched_intent_phrases': self.matched_intent_phrases,
            'matched_entity_keywords': self.matched_entity,
            'matched_location_keywords': self.matched_location,
            'inferred_location_from_subreddit': self.inferred_location_from_subreddit,
            'match_summary': self.match_summary,
            'failed_reasons': self.failed_reasons,
        }


class KeywordFilterV3:
    """
    Enhanced keyword filter with soft-pass mode.
    
    Matching Rule:
    - STRICT: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)
    - SOFT: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 LOCATION) AND (weak entity match)
    
    Features:
    - INTENT_PHRASE fallback
    - Subreddit-based location inference
    - Soft-pass mode to prevent zero-post runs
    - Drop-reason logging
    """
    
    # Weak entity keywords (for soft-pass mode)
    WEAK_ENTITY_KEYWORDS = {
        'housing', 'accommodation', 'rental', 'place to live', 'living space',
        'affordable housing', 'low income housing', 'senior housing', 'section 8'
    }
    
    def __init__(
        self,
        action_keywords: Optional[Set[str]] = None,
        intent_phrase_keywords: Optional[Set[str]] = None,
        entity_keywords: Optional[Set[str]] = None,
        location_keywords: Optional[Set[str]] = None,
        client_id: str = 'default'
    ):
        """
        Initialize the enhanced keyword filter.
        
        Args:
            action_keywords: Set of ACTION keywords
            intent_phrase_keywords: Set of INTENT_PHRASE keywords
            entity_keywords: Set of ENTITY keywords
            location_keywords: Set of LOCATION keywords
            client_id: Client identifier
        """
        self.client_id = client_id
        self.matcher = AhoCorasickMatcher()
        
        # Statistics tracking
        self._stats: Dict[str, Tuple[int, int]] = {}
        self._drop_reasons: List[Dict[str, Any]] = []
        
        # Load keywords
        if action_keywords:
            for kw in action_keywords:
                self.matcher.add_keyword(kw, KeywordCategory.ACTION)
        
        if intent_phrase_keywords:
            for kw in intent_phrase_keywords:
                self.matcher.add_keyword(kw, KeywordCategory.INTENT_PHRASE)
        
        if entity_keywords:
            for kw in entity_keywords:
                self.matcher.add_keyword(kw, KeywordCategory.ENTITY)
        
        if location_keywords:
            for kw in location_keywords:
                self.matcher.add_keyword(kw, KeywordCategory.LOCATION)
        
        # Build the matcher
        self.matcher.build()
        
        counts = self.matcher.get_keyword_counts()
        logger.info(
            f"KeywordFilterV3 initialized: "
            f"{counts['action']} ACTION, "
            f"{counts.get('intent_phrase', 0)} INTENT_PHRASE, "
            f"{counts['entity']} ENTITY, "
            f"{counts['location']} LOCATION keywords"
        )
    
    @classmethod
    def from_database(cls, db_session, client_id: str = 'default') -> 'KeywordFilterV3':
        """Create filter from database with all keyword categories."""
        from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
        
        repo = KeywordRepositoryV2(db_session)
        
        # Get all keyword categories
        action_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.ACTION, client_id=client_id, active_only=True
        )
        intent_phrase_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.INTENT_PHRASE, client_id=client_id, active_only=True
        )
        entity_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.ENTITY, client_id=client_id, active_only=True
        )
        location_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.LOCATION, client_id=client_id, active_only=True
        )
        
        return cls(
            action_keywords=action_keywords,
            intent_phrase_keywords=intent_phrase_keywords,
            entity_keywords=entity_keywords,
            location_keywords=location_keywords,
            client_id=client_id
        )
    
    def match_post(self, post: Dict[str, Any]) -> FilterResultV3:
        """
        Match a post with enhanced filtering logic.
        
        Returns FilterResultV3 with status (pending_strict, pending_soft, or discarded).
        """
        # Combine title and body
        title = post.get('title') or ''
        body = post.get('body') or ''
        combined_text = f"{title} {body}"
        subreddit = post.get('subreddit', '')
        
        # Get subreddit-based location inference
        inferred_location = get_location_from_subreddit(subreddit)
        
        # Match keywords first
        result = self.matcher.match_category_order(combined_text)
        
        # Add inferred location if found (and subreddit is California-related)
        has_location = result.has_location
        if inferred_location:
            # Add inferred location to matched set
            result.matched_location.add(inferred_location)
            has_location = True
        
        # Check if subreddit is California-related
        is_california = is_california_subreddit(subreddit) or bool(inferred_location)
        
        # If not California subreddit and no location in text, reject early
        if not is_california and not has_location:
            return self._create_discarded_result(
                post=post,
                result=result,
                inferred_location=inferred_location,
                failed_reasons=[DropReasonCode.OUTSIDE_CALIFORNIA.value, DropReasonCode.NO_LOCATION.value]
            )
        
        # Determine status
        has_intent = result.has_intent
        has_entity = result.has_entity
        
        # Check for weak entity match (for soft-pass)
        weak_entity_match = self._check_weak_entity(combined_text)
        
        # Determine status
        if has_intent and has_entity and has_location:
            # STRICT PASS: All requirements met
            status = PostStatus.PENDING_STRICT
            failed_reasons = []
        elif has_intent and has_location and (has_entity or weak_entity_match):
            # SOFT PASS: Intent + Location + (Entity or Weak Entity)
            status = PostStatus.PENDING_SOFT
            failed_reasons = []
            if not has_entity:
                # Add weak entity to matched list for transparency
                result.matched_entity.update(weak_entity_match)
        else:
            # DISCARDED: Missing requirements
            failed_reasons = []
            if not has_intent:
                failed_reasons.append(DropReasonCode.NO_ACTION_OR_INTENT.value)
            if not has_entity and not weak_entity_match:
                failed_reasons.append(DropReasonCode.NO_ENTITY.value)
            if not has_location:
                failed_reasons.append(DropReasonCode.NO_LOCATION.value)
            if not is_california:
                failed_reasons.append(DropReasonCode.OUTSIDE_CALIFORNIA.value)
            
            status = PostStatus.DISCARDED
        
        # Create result
        filter_result = FilterResultV3(
            status=status,
            matched_action=sorted(result.matched_action),
            matched_intent_phrases=sorted(result.matched_intent_phrases),
            matched_entity=sorted(result.matched_entity),
            matched_location=sorted(result.matched_location),
            inferred_location_from_subreddit=inferred_location,
            match_summary=result.get_match_summary(),
            failed_reasons=failed_reasons
        )
        
        # Log drop reason if discarded
        if status == PostStatus.DISCARDED:
            self._log_drop_reason(post, filter_result)
        
        return filter_result
    
    def _check_weak_entity(self, text: str) -> Set[str]:
        """Check for weak entity keywords (for soft-pass mode)."""
        normalized = normalize_text(text)
        matched = set()
        
        for weak_entity in self.WEAK_ENTITY_KEYWORDS:
            if weak_entity in normalized:
                matched.add(weak_entity)
        
        return matched
    
    def _create_discarded_result(
        self,
        post: Dict[str, Any],
        result: CategoryMatchResult,
        inferred_location: Optional[str],
        failed_reasons: List[str]
    ) -> FilterResultV3:
        """Create a discarded result with drop reason logging."""
        filter_result = FilterResultV3(
            status=PostStatus.DISCARDED,
            matched_action=sorted(result.matched_action),
            matched_intent_phrases=sorted(result.matched_intent_phrases),
            matched_entity=sorted(result.matched_entity),
            matched_location=sorted(result.matched_location),
            inferred_location_from_subreddit=inferred_location,
            failed_reasons=failed_reasons
        )
        
        self._log_drop_reason(post, filter_result)
        return filter_result
    
    def _log_drop_reason(self, post: Dict[str, Any], result: FilterResultV3) -> None:
        """Log drop reason for analytics."""
        self._drop_reasons.append({
            'reddit_post_id': post.get('post_id', ''),
            'subreddit': post.get('subreddit', ''),
            'title': post.get('title', ''),
            'failed_reasons': result.failed_reasons,
            'matched_action_keywords': result.matched_action,
            'matched_intent_phrases': result.matched_intent_phrases,
            'matched_entity_keywords': result.matched_entity,
            'matched_location_keywords': result.matched_location,
            'inferred_location_from_subreddit': result.inferred_location_from_subreddit,
        })
    
    def filter_posts(self, posts: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[FilterResultV3]]:
        """
        Filter posts with soft-pass mode.
        
        Returns:
            Tuple of (strict_posts, soft_posts, all_results)
        """
        strict_posts = []
        soft_posts = []
        all_results = []
        
        for post in posts:
            result = self.match_post(post)
            all_results.append(result)
            
            if result.status == PostStatus.PENDING_STRICT:
                post['_keyword_match'] = result.to_dict()
                post['_filter_status'] = 'pending_strict'
                strict_posts.append(post)
            elif result.status == PostStatus.PENDING_SOFT:
                post['_keyword_match'] = result.to_dict()
                post['_filter_status'] = 'pending_soft'
                soft_posts.append(post)
        
        logger.info(
            f"KeywordFilterV3: {len(strict_posts)} strict, {len(soft_posts)} soft, "
            f"{len(posts) - len(strict_posts) - len(soft_posts)} discarded"
        )
        
        return strict_posts, soft_posts, all_results
    
    def get_drop_reasons(self) -> List[Dict[str, Any]]:
        """Get all logged drop reasons."""
        return self._drop_reasons.copy()
    
    def clear_drop_reasons(self) -> None:
        """Clear drop reasons for new crawl run."""
        self._drop_reasons.clear()
    
    def get_stats(self) -> Dict[str, Tuple[int, int]]:
        """Get keyword statistics."""
        return self._stats.copy()
    
    def reset_stats(self) -> None:
        """Reset statistics."""
        self._stats.clear()
        self._drop_reasons.clear()

