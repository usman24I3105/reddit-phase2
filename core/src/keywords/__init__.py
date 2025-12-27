"""
Keyword matching system for scalable keyword filtering.

V2 System Features:
- Category-based matching (ACTION, ENTITY, LOCATION)
- Aho-Corasick automaton for high-performance matching
- Text normalization for consistent matching
- Analytics tracking per crawl run
"""
from .matcher import KeywordMatcher, MatchResult
from .set_matcher import SetKeywordMatcher
from .repository import KeywordRepository

# V2 System
from .text_normalizer import TextNormalizer, normalize_text, normalize_keyword
from .aho_corasick_matcher import AhoCorasickMatcher, CategoryMatchResult, KeywordCategory
from .keyword_repository_v2 import KeywordRepositoryV2

__all__ = [
    # V1 (legacy)
    'KeywordMatcher',
    'MatchResult',
    'SetKeywordMatcher',
    'KeywordRepository',
    # V2 (high-precision)
    'TextNormalizer',
    'normalize_text',
    'normalize_keyword',
    'AhoCorasickMatcher',
    'CategoryMatchResult',
    'KeywordCategory',
    'KeywordRepositoryV2',
]


