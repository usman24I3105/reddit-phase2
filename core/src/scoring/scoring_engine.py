import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from ..utils.logging import get_logger
from ..config.settings import FilterConfig, AIConfig

logger = get_logger(__name__)

try:
    from ..ai.openai_service import OpenAIService
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    logger.warning("OpenAI service not available")


@dataclass
class PostScore:
    total_score: float = 0.0
    intent_score: float = 0.0
    entity_score: float = 0.0
    location_score: float = 0.0
    engagement_score: float = 0.0
    freshness_score: float = 0.0
    ai_score: float = 0.0
    matched_intent_keywords: List[str] = field(default_factory=list)
    matched_entity_keywords: List[str] = field(default_factory=list)
    matched_location_keywords: List[str] = field(default_factory=list)
    score_summary: str = ""
    ai_analysis: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> dict:
        result = {
            'total_score': round(self.total_score, 2),
            'intent_score': round(self.intent_score, 2),
            'entity_score': round(self.entity_score, 2),
            'location_score': round(self.location_score, 2),
            'engagement_score': round(self.engagement_score, 2),
            'freshness_score': round(self.freshness_score, 2),
            'ai_score': round(self.ai_score, 2) if self.ai_score else 0.0,
            'matched_intent_keywords': self.matched_intent_keywords,
            'matched_entity_keywords': self.matched_entity_keywords,
            'matched_location_keywords': self.matched_location_keywords,
            'score_summary': self.score_summary,
        }
        if self.ai_analysis:
            result['ai_analysis'] = self.ai_analysis
        return result


class ScoringEngine:
    DEFAULT_MIN_SCORE = getattr(FilterConfig, 'MIN_RELEVANCE_SCORE', 25)
    INTENT_MAX = 50
    ENTITY_MAX = 15
    LOCATION_MAX = 15
    ENGAGEMENT_MAX = 15
    FRESHNESS_MAX = 5
    
    def __init__(
        self,
        intent_weights: Optional[Dict[str, int]] = None,
        entity_keywords: Optional[Set[str]] = None,
        location_keywords: Optional[Set[str]] = None,
        min_score: float = DEFAULT_MIN_SCORE,
        enable_ai: bool = True
    ):
        self.min_score = min_score
        self.enable_ai = enable_ai and AIConfig.ENABLE_AI_ANALYSIS and AI_AVAILABLE
        self.ai_weight = AIConfig.AI_WEIGHT if self.enable_ai else 0.0
        
        if intent_weights:
            self.intent_weights = intent_weights
        else:
            self.intent_weights = self._load_intent_weights()
        
        if entity_keywords:
            self.entity_keywords = entity_keywords
        else:
            self.entity_keywords = self._get_default_entity_keywords()
        
        if location_keywords:
            self.location_keywords = location_keywords
        else:
            self.location_keywords = self._get_default_location_keywords()
        
        self.ai_service = None
        if self.enable_ai:
            try:
                self.ai_service = OpenAIService(api_key=AIConfig.OPENAI_API_KEY)
                logger.info("AI analysis enabled")
            except Exception as e:
                logger.warning(f"Failed to initialize AI service: {e}. Continuing without AI.")
                self.enable_ai = False
                self.ai_service = None
        
        logger.info(
            f"ScoringEngine initialized: "
            f"{len(self.intent_weights)} intent keywords, "
            f"{len(self.entity_keywords)} entity keywords, "
            f"{len(self.location_keywords)} location keywords, "
            f"min_score={min_score}, "
            f"AI_enabled={self.enable_ai}"
        )
    
    def _load_intent_weights(self) -> Dict[str, int]:
        try:
            weights_path = Path(__file__).parent.parent.parent.parent.parent / 'keywords' / 'intent_weights_v2.json'
            if weights_path.exists():
                with open(weights_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load intent weights from file: {e}")
        
        return self._get_default_intent_weights()
    
    def _get_default_intent_weights(self) -> Dict[str, int]:
        return {
            "buy a house in": 12,
            "buying a house in": 12,
            "first time home buyer": 12,
            "first-time homebuyer": 12,
            "want to buy a house": 12,
            "looking to buy a home": 12,
            "ready to buy": 12,
            "planning to buy a house": 12,
            "mortgage rates": 11,
            "preapproval": 11,
            "pre-approval": 11,
            "down payment": 11,
            "closing costs": 11,
            "making an offer": 11,
            "pre approved": 11,
            "home loan": 11,
            "bidding war": 10,
            "contingencies": 10,
            "home inspection": 10,
            "offer accepted": 10,
            "under contract": 10,
            "escrow": 10,
            "real estate": 9,
            "housing market": 9,
            "home prices": 9,
            "house prices": 9,
            "property prices": 9,
            "real estate agent": 9,
            "realtor": 9,
            "rent vs buy": 8,
            "should i rent or buy": 8,
            "rent or buy": 8,
            "renting vs buying": 8,
            "moving to": 7,
            "relocating to": 7,
            "planning to move to": 7,
            "thinking about moving to": 7,
            "best neighborhoods": 6,
            "safe neighborhoods": 6,
            "good neighborhoods": 6,
            "nice neighborhoods": 6,
            "family friendly neighborhoods": 6,
            "living in": 5,
            "areas to avoid": 5,
            "schools": 5,
            "school districts": 5,
            "cost of living": 5,
            "commute": 4,
            "traffic": 4,
            "wildfire": 4,
            "earthquake": 4,
            "flood": 3,
            "any advice": 3,
            "anyone": 3,
            "regret": 2,
            "leaving": 2,
        }
    
    def _get_default_entity_keywords(self) -> Set[str]:
        return {
            'house', 'home', 'apartment', 'condo', 'condominium', 'townhouse',
            'townhome', 'property', 'duplex', 'triplex', 'fourplex',
            'single family', 'multi family', 'sfh', 'mfh',
            'bedroom', 'bathroom', 'sqft', 'square feet', 'sq ft',
            'garage', 'backyard', 'yard', 'lot', 'acre',
            'rental', 'housing', 'residence', 'dwelling', 'unit',
            'affordable housing', 'low income housing', 'senior housing',
            'section 8', 'housing voucher',
            'listing', 'listed', 'for sale', 'on market',
        }
    
    def _get_default_location_keywords(self) -> Set[str]:
        return {
            'los angeles', 'la', 'san francisco', 'sf', 'san diego', 'sd',
            'san jose', 'sacramento', 'fresno', 'oakland', 'long beach',
            'bakersfield', 'anaheim', 'santa ana', 'riverside', 'stockton',
            'irvine', 'chula vista', 'fremont', 'san bernardino', 'modesto',
            'fontana', 'moreno valley', 'glendale', 'huntington beach',
            'santa clarita', 'garden grove', 'oceanside', 'rancho cucamonga',
            'ontario', 'santa rosa', 'elk grove', 'corona', 'lancaster',
            'palmdale', 'salinas', 'pomona', 'hayward', 'escondido',
            'sunnyvale', 'torrance', 'pasadena', 'orange', 'fullerton',
            'thousand oaks', 'roseville', 'concord', 'simi valley',
            'santa clara', 'victorville', 'vallejo', 'berkeley', 'el monte',
            'downey', 'costa mesa', 'inglewood', 'carlsbad', 'san buenaventura',
            'ventura', 'fairfield', 'west covina', 'murrieta', 'richmond',
            'norwalk', 'antioch', 'temecula', 'burbank', 'daly city',
            'el cajon', 'san mateo', 'clovis', 'compton', 'jurupa valley',
            'vista', 'south gate', 'mission viejo', 'vacaville', 'carson',
            'bay area', 'silicon valley', 'southern california', 'socal',
            'northern california', 'norcal', 'central valley', 'inland empire',
            'orange county', 'oc', 'la county', 'sf bay',
            'california', 'ca', 'cali',
        }
    
    @classmethod
    def from_database(cls, db_session, client_id: str = 'default', min_score: float = DEFAULT_MIN_SCORE, enable_ai: bool = True) -> 'ScoringEngine':
        from ..keywords.keyword_repository_v2 import KeywordRepositoryV2
        from ..db.keyword_models import KeywordCategory
        
        repo = KeywordRepositoryV2(db_session)
        
        entity_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.ENTITY, client_id=client_id, active_only=True
        )
        
        location_keywords = repo.get_normalized_keywords_by_category(
            KeywordCategory.LOCATION, client_id=client_id, active_only=True
        )
        
        return cls(
            entity_keywords=entity_keywords,
            location_keywords=location_keywords,
            min_score=min_score,
            enable_ai=enable_ai
        )
    
    def _normalize_text(self, text: str) -> str:
        if not text:
            return ""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def _find_keyword_matches(self, text: str, keywords: Dict[str, int]) -> Tuple[List[str], float]:
        normalized_text = self._normalize_text(text)
        matched = []
        total_score = 0.0
        
        for keyword, weight in keywords.items():
            normalized_keyword = self._normalize_text(keyword)
            if normalized_keyword in normalized_text:
                matched.append(keyword)
                total_score += weight
        
        return matched, total_score
    
    def _find_set_matches(self, text: str, keywords: Set[str]) -> List[str]:
        normalized_text = self._normalize_text(text)
        matched = []
        
        for keyword in keywords:
            normalized_keyword = self._normalize_text(keyword)
            if normalized_keyword in normalized_text:
                matched.append(keyword)
        
        return matched
    
    def _calculate_engagement_score(self, upvotes: int, num_comments: int) -> float:
        import math
        
        if upvotes > 0:
            upvote_score = min(9, math.log10(upvotes + 1) * 3)
        else:
            upvote_score = 0
        
        if num_comments > 0:
            comment_score = min(6, math.log10(num_comments + 1) * 3)
        else:
            comment_score = 0
        
        return min(self.ENGAGEMENT_MAX, upvote_score + comment_score)
    
    def _calculate_freshness_score(self, hours_old: float) -> float:
        if hours_old < 2:
            return 5.0
        elif hours_old < 6:
            return 4.0
        elif hours_old < 12:
            return 3.0
        elif hours_old < 24:
            return 2.0
        elif hours_old < 48:
            return 1.0
        else:
            return 0.0
    
    def score_post(self, post: Dict[str, Any], keywords_context: Optional[Dict[str, List[str]]] = None) -> PostScore:
        title = post.get('title', '') or ''
        body = post.get('body', '') or ''
        combined_text = f"{title} {body}"
        
        matched_intent, intent_raw_score = self._find_keyword_matches(
            combined_text, self.intent_weights
        )
        max_possible_intent = sum(sorted(self.intent_weights.values(), reverse=True)[:5])
        intent_score = min(self.INTENT_MAX, (intent_raw_score / max_possible_intent) * self.INTENT_MAX)
        
        matched_entity = self._find_set_matches(combined_text, self.entity_keywords)
        entity_score = min(self.ENTITY_MAX, len(matched_entity) * 5)
        
        matched_location = self._find_set_matches(combined_text, self.location_keywords)
        location_score = self.LOCATION_MAX if matched_location else 0
        
        upvotes = post.get('upvotes', 0) or post.get('score', 0) or 0
        num_comments = post.get('num_comments', 0) or post.get('comments', 0) or 0
        engagement_score = self._calculate_engagement_score(upvotes, num_comments)
        
        from datetime import datetime
        created_utc = post.get('created_utc')
        if created_utc:
            if isinstance(created_utc, datetime):
                hours_old = (datetime.utcnow() - created_utc).total_seconds() / 3600
            else:
                hours_old = 24
        else:
            hours_old = 24
        freshness_score = self._calculate_freshness_score(hours_old)
        
        traditional_score = (
            intent_score + 
            entity_score + 
            location_score + 
            engagement_score + 
            freshness_score
        )
        
        ai_score = 0.0
        ai_analysis = None
        
        if self.enable_ai and self.ai_service:
            try:
                ai_analysis = self.ai_service.analyze_post_relevance(post, keywords_context)
                ai_score = ai_analysis.get('relevance_score', 0.0)
                logger.debug(f"AI analysis: score={ai_score}, recommendation={ai_analysis.get('recommendation')}")
            except Exception as e:
                logger.warning(f"AI analysis failed for post: {str(e)}")
                ai_analysis = None
                ai_score = 0.0
        
        if self.ai_weight > 0 and ai_score > 0:
            traditional_weight = 1.0 - self.ai_weight
            total_score = (traditional_score * traditional_weight) + (ai_score * self.ai_weight)
        else:
            total_score = traditional_score
        
        summary_parts = []
        if matched_intent:
            summary_parts.append(f"Intent: {matched_intent[:3]}")
        if matched_entity:
            summary_parts.append(f"Entity: {matched_entity[:2]}")
        if matched_location:
            summary_parts.append(f"Location: {matched_location[:2]}")
        if ai_analysis:
            summary_parts.append(f"AI: {ai_analysis.get('relevance_reason', '')[:30]}")
        summary = " | ".join(summary_parts) if summary_parts else "No strong matches"
        
        return PostScore(
            total_score=total_score,
            intent_score=intent_score,
            entity_score=entity_score,
            location_score=location_score,
            engagement_score=engagement_score,
            freshness_score=freshness_score,
            ai_score=ai_score,
            matched_intent_keywords=matched_intent,
            matched_entity_keywords=matched_entity,
            matched_location_keywords=matched_location,
            score_summary=summary,
            ai_analysis=ai_analysis
        )
    
    def is_high_quality_lead(self, post: Dict[str, Any], keywords_context: Optional[Dict[str, List[str]]] = None) -> Tuple[bool, PostScore]:
        score = self.score_post(post, keywords_context)
        return score.total_score >= self.min_score, score
    
    def filter_and_score_posts(
        self, 
        posts: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        qualified = []
        rejected = []
        
        for post in posts:
            is_qualified, score = self.is_high_quality_lead(post)
            
            if is_qualified:
                post['_score'] = score.to_dict()
                post['relevance_score'] = score.total_score
                qualified.append(post)
            else:
                post['_score'] = score.to_dict()
                rejected.append(post)
        
        logger.info(
            f"Scoring complete: {len(qualified)} qualified (>= {self.min_score}), "
            f"{len(rejected)} rejected (< {self.min_score})"
        )
        
        return qualified, rejected
    
    def get_score_distribution(self, posts: List[Dict[str, Any]]) -> Dict[str, int]:
        distribution = {
            'excellent (80-100)': 0,
            'good (60-79)': 0,
            'moderate (40-59)': 0,
            'low (20-39)': 0,
            'very_low (0-19)': 0,
        }
        
        for post in posts:
            score = self.score_post(post).total_score
            
            if score >= 80:
                distribution['excellent (80-100)'] += 1
            elif score >= 60:
                distribution['good (60-79)'] += 1
            elif score >= 40:
                distribution['moderate (40-59)'] += 1
            elif score >= 20:
                distribution['low (20-39)'] += 1
            else:
                distribution['very_low (0-19)'] += 1
        
        return distribution

