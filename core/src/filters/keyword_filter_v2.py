"""
High-precision keyword filter for California real estate posts.

Matching Rule: (≥1 ACTION) AND (≥1 ENTITY) AND (≥1 LOCATION)

Categories:
- ACTION: Intent keywords (buy, sell, rent, lease, relocating, moving)
- ENTITY: Real-estate object keywords (house, apartment, condo, property)
- LOCATION: California locations (cities, counties, neighborhoods)

Features:
- Deterministic, explainable, auditable
- Category-wise short-circuit evaluation for efficiency
- Stores matched keywords for transparency
- Analytics-first design
"""
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from ..keywords.aho_corasick_matcher import AhoCorasickMatcher, CategoryMatchResult, KeywordCategory
from ..keywords.text_normalizer import normalize_text
from ..utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FilterResult:
    """
    Result of keyword filtering for a single post.
    
    Provides full transparency on why a post was kept or rejected.
    """
    matched: bool
    matched_action: List[str] = field(default_factory=list)
    matched_entity: List[str] = field(default_factory=list)
    matched_location: List[str] = field(default_factory=list)
    match_summary: str = ""
    rejection_reason: str = ""
    
    def to_dict(self) -> dict:
        return {
            'matched': self.matched,
            'matched_action_keywords': self.matched_action,
            'matched_entity_keywords': self.matched_entity,
            'matched_location_keywords': self.matched_location,
            'match_summary': self.match_summary,
            'rejection_reason': self.rejection_reason,
        }


class KeywordFilterV2:
    """
    High-precision keyword filter using category-based matching.
    
    Matching Rule: Post is valid ONLY IF:
    - (≥1 ACTION keyword) AND
    - (≥1 ENTITY keyword) AND  
    - (≥1 LOCATION keyword)
    
    This aggressive filtering is intentional to achieve maximum precision.
    Quality over quantity: 20 perfect posts > 7000 noisy posts.
    """
    
    def __init__(
        self,
        action_keywords: Optional[Set[str]] = None,
        entity_keywords: Optional[Set[str]] = None,
        location_keywords: Optional[Set[str]] = None,
        client_id: str = 'default'
    ):
        """
        Initialize the keyword filter.
        
        Args:
            action_keywords: Set of ACTION keywords (or load from DB)
            entity_keywords: Set of ENTITY keywords (or load from DB)
            location_keywords: Set of LOCATION keywords (or load from DB)
            client_id: Client identifier for multi-tenant support
        """
        self.client_id = client_id
        self.matcher = AhoCorasickMatcher()
        
        # Statistics tracking
        self._stats: Dict[str, Tuple[int, int]] = {}  # keyword -> (matched, kept)
        
        # Load keywords if provided
        if action_keywords:
            for kw in action_keywords:
                self.matcher.add_keyword(kw, KeywordCategory.ACTION)
        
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
            f"KeywordFilterV2 initialized: "
            f"{counts['action']} ACTION, "
            f"{counts['entity']} ENTITY, "
            f"{counts['location']} LOCATION keywords"
        )
    
    @classmethod
    def from_database(cls, db_session, client_id: str = 'default') -> 'KeywordFilterV2':
        """
        Create filter instance with keywords loaded from database.
        
        Args:
            db_session: SQLAlchemy database session
            client_id: Client identifier
        
        Returns:
            Initialized KeywordFilterV2 instance
        """
        from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
        
        repo = KeywordRepositoryV2(db_session)
        keywords = repo.get_all_keywords_grouped(client_id=client_id, active_only=True)
        
        return cls(
            action_keywords=keywords['action'],
            entity_keywords=keywords['entity'],
            location_keywords=keywords['location'],
            client_id=client_id
        )
    
    def match_post(self, post: Dict[str, Any]) -> FilterResult:
        """
        Check if a single post matches keyword rules.
        
        Matching Rule: (≥1 ACTION) AND (≥1 ENTITY) AND (≥1 LOCATION)
        
        Args:
            post: Normalized post dictionary with 'title' and 'body'
        
        Returns:
            FilterResult with match status and matched keywords
        """
        # Combine title and body
        title = post.get('title') or ''
        body = post.get('body') or ''
        combined_text = f"{title} {body}"
        
        # Use category-order matching for efficiency
        result = self.matcher.match_category_order(combined_text)
        
        # Update statistics
        self._update_stats(result, result.matched)
        
        if result.matched:
            # Post matches all three categories
            summary = result.get_match_summary()
            
            logger.debug(
                f"Post {post.get('post_id', 'unknown')} MATCHED: {summary}"
            )
            
            return FilterResult(
                matched=True,
                matched_action=sorted(result.matched_action),
                matched_entity=sorted(result.matched_entity),
                matched_location=sorted(result.matched_location),
                match_summary=summary
            )
        else:
            # Determine rejection reason
            rejection = self._get_rejection_reason(result)
            
            logger.debug(
                f"Post {post.get('post_id', 'unknown')} REJECTED: {rejection}"
            )
            
            return FilterResult(
                matched=False,
                matched_action=sorted(result.matched_action),
                matched_entity=sorted(result.matched_entity),
                matched_location=sorted(result.matched_location),
                rejection_reason=rejection
            )
    
    def filter_posts(self, posts: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[FilterResult]]:
        """
        Filter a list of posts by keyword rules.
        
        Returns both filtered posts and their match results for transparency.
        
        Args:
            posts: List of normalized post dictionaries
        
        Returns:
            Tuple of (filtered_posts, filter_results)
        """
        counts = self.matcher.get_keyword_counts()
        if counts['total'] == 0:
            logger.warning("No keywords configured - rejecting all posts for safety")
            return [], [FilterResult(matched=False, rejection_reason="No keywords configured") for _ in posts]
        
        filtered_posts = []
        all_results = []
        
        for post in posts:
            result = self.match_post(post)
            all_results.append(result)
            
            if result.matched:
                # Attach match info to post for later use
                post['_keyword_match'] = result.to_dict()
                filtered_posts.append(post)
        
        # Log summary
        logger.info(
            f"KeywordFilterV2: {len(filtered_posts)}/{len(posts)} posts matched "
            f"({len(posts) - len(filtered_posts)} rejected)"
        )
        
        if filtered_posts:
            logger.info(f"Acceptance rate: {len(filtered_posts)/len(posts)*100:.1f}%")
        
        return filtered_posts, all_results
    
    def _get_rejection_reason(self, result: CategoryMatchResult) -> str:
        """Generate human-readable rejection reason."""
        missing = []
        
        if not result.has_action:
            missing.append("ACTION (intent)")
        if not result.has_entity:
            missing.append("ENTITY (real estate object)")
        if not result.has_location:
            missing.append("LOCATION (California place)")
        
        return f"Missing: {', '.join(missing)}"
    
    def _update_stats(self, result: CategoryMatchResult, kept: bool) -> None:
        """Update keyword statistics."""
        # Update ACTION keyword stats
        for kw in result.matched_action:
            matched, filtered = self._stats.get(kw, (0, 0))
            self._stats[kw] = (matched + 1, filtered + (1 if kept else 0))
        
        # Update ENTITY keyword stats
        for kw in result.matched_entity:
            matched, filtered = self._stats.get(kw, (0, 0))
            self._stats[kw] = (matched + 1, filtered + (1 if kept else 0))
        
        # Update LOCATION keyword stats
        for kw in result.matched_location:
            matched, filtered = self._stats.get(kw, (0, 0))
            self._stats[kw] = (matched + 1, filtered + (1 if kept else 0))
    
    def get_stats(self) -> Dict[str, Tuple[int, int]]:
        """
        Get keyword statistics from this filter run.
        
        Returns:
            Dict of {keyword: (matched_count, kept_count)}
        """
        return self._stats.copy()
    
    def reset_stats(self) -> None:
        """Reset statistics for a new crawl run."""
        self._stats.clear()
    
    def get_keyword_counts(self) -> Dict[str, int]:
        """Get count of loaded keywords by category."""
        return self.matcher.get_keyword_counts()
    
    def reload_from_database(self, db_session) -> None:
        """
        Reload keywords from database.
        Useful when keywords are updated.
        
        Args:
            db_session: SQLAlchemy database session
        """
        from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
        
        repo = KeywordRepositoryV2(db_session)
        keywords = repo.get_all_keywords_grouped(client_id=self.client_id, active_only=True)
        
        # Clear and reload
        self.matcher.clear()
        
        for kw in keywords['action']:
            self.matcher.add_keyword(kw, KeywordCategory.ACTION)
        
        for kw in keywords['entity']:
            self.matcher.add_keyword(kw, KeywordCategory.ENTITY)
        
        for kw in keywords['location']:
            self.matcher.add_keyword(kw, KeywordCategory.LOCATION)
        
        self.matcher.build()
        
        counts = self.matcher.get_keyword_counts()
        logger.info(
            f"Keywords reloaded: "
            f"{counts['action']} ACTION, "
            f"{counts['entity']} ENTITY, "
            f"{counts['location']} LOCATION"
        )


# ─────────────────────────────────────────────────────────────────────────────
# DEFAULT KEYWORDS (Extracted from provided keyword files)
# ─────────────────────────────────────────────────────────────────────────────

# ACTION keywords: Intent words from master_templates_v3_complete.txt
DEFAULT_ACTION_KEYWORDS = {
    # Core moving/relocation
    "moving to", "move to", "moving into", "relocating to", "relocate to",
    "planning to move", "considering moving", "thinking of moving",
    "should i move", "anyone moved to", "tips for moving", "moving advice",
    
    # Living/lifestyle
    "living in", "anyone living in", "what is it like living",
    "good place to live", "quality of life", "cost of living",
    "can i afford to live", "things to know before moving",
    
    # Life stage situations
    "moving with family", "moving with kids", "moving as a couple",
    "moving for work", "job relocation", "remote work living",
    "retiring in", "moving on a budget",
    
    # Renting
    "renting in", "looking to rent", "rent vs buy", "should i rent or buy",
    "lease", "tenant", "landlord",
    
    # Buying (HIGH INTENT)
    "buy a house", "buying a house", "buy home", "buy property",
    "looking to buy", "want to buy", "trying to buy",
    "first time home buyer", "first-time homebuyer",
    "is it worth buying", "best time to buy", "good time to buy",
    
    # Financing/mortgage
    "mortgage", "preapproval", "pre-approval",
    "how much house can i afford", "down payment", "closing costs",
    "fha loan", "va loan", "conventional loan",
    
    # Transaction/offer
    "making an offer", "offer strategy", "bidding war",
    "contingencies", "home inspection", "appraisal",
    "seller disclosures", "escrow", "cash offer",
    
    # Research
    "best neighborhoods", "safe neighborhoods", "affordable neighborhoods",
    "family friendly", "where should i live", "best area to live",
    "best area to buy", "areas to avoid",
    
    # Reddit-specific
    "any advice", "any recommendations", "help me decide",
    "anyone have experience", "honest opinions",
}

# ENTITY keywords: Real estate objects
DEFAULT_ENTITY_KEYWORDS = {
    # Housing types
    "house", "home", "apartment", "condo", "condominium",
    "townhouse", "townhome", "duplex", "triplex",
    "property", "unit", "studio", "loft",
    "single family", "multi family", "rental",
    
    # Real estate terms
    "real estate", "housing", "residence", "dwelling",
    "new construction", "fixer upper", "starter home",
    
    # Specific features
    "bedroom", "bathroom", "sqft", "square feet",
    "garage", "backyard", "pool", "hoa",
}

# LOCATION keywords will be loaded from places_california_complete_v2.txt
# This is a sample set - full set should be loaded from database
DEFAULT_LOCATION_KEYWORDS = {
    # Major cities
    "los angeles", "san francisco", "san diego", "san jose",
    "sacramento", "fresno", "oakland", "long beach",
    "bakersfield", "anaheim", "santa ana", "riverside",
    "irvine", "stockton", "fremont", "modesto",
    
    # Regions
    "bay area", "socal", "norcal", "inland empire",
    "silicon valley", "orange county", "la county",
    
    # State
    "california", "ca", "cali",
}


def create_default_filter() -> KeywordFilterV2:
    """
    Create a filter with default keywords.
    For production, use KeywordFilterV2.from_database() instead.
    
    Returns:
        KeywordFilterV2 with default keywords
    """
    return KeywordFilterV2(
        action_keywords=DEFAULT_ACTION_KEYWORDS,
        entity_keywords=DEFAULT_ENTITY_KEYWORDS,
        location_keywords=DEFAULT_LOCATION_KEYWORDS
    )


