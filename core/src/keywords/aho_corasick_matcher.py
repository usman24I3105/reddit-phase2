"""
Aho-Corasick based keyword matcher for high-performance matching.

Scales to millions of keywords with O(n + m + z) time complexity:
- n = text length
- m = total keyword patterns length  
- z = number of matches found

This implementation supports:
- Category-based keyword matching (ACTION, ENTITY, LOCATION)
- Short-circuit evaluation for early exit
- Phrase matching (multi-word keywords)
- Preloaded keyword sets for efficiency
"""
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple
from enum import Enum
from .text_normalizer import TextNormalizer, normalize_text


class KeywordCategory(str, Enum):
    """Keyword category for filtering"""
    ACTION = "ACTION"
    INTENT_PHRASE = "INTENT_PHRASE"
    ENTITY = "ENTITY"
    LOCATION = "LOCATION"


@dataclass
class TrieNode:
    """Node in the Aho-Corasick trie"""
    children: Dict[str, 'TrieNode'] = field(default_factory=dict)
    failure_link: Optional['TrieNode'] = None
    output: Set[Tuple[str, KeywordCategory]] = field(default_factory=set)
    is_end: bool = False


@dataclass
class CategoryMatchResult:
    """Result of category-based matching"""
    matched: bool
    matched_action: Set[str] = field(default_factory=set)
    matched_intent_phrases: Set[str] = field(default_factory=set)
    matched_entity: Set[str] = field(default_factory=set)
    matched_location: Set[str] = field(default_factory=set)
    
    @property
    def has_action(self) -> bool:
        return len(self.matched_action) > 0
    
    @property
    def has_intent(self) -> bool:
        """Has ACTION OR INTENT_PHRASE"""
        return len(self.matched_action) > 0 or len(self.matched_intent_phrases) > 0
    
    @property
    def has_entity(self) -> bool:
        return len(self.matched_entity) > 0
    
    @property
    def has_location(self) -> bool:
        return len(self.matched_location) > 0
    
    def get_match_summary(self) -> str:
        """Generate human-readable match summary"""
        parts = []
        if self.matched_action:
            parts.append(sorted(self.matched_action)[0])
        elif self.matched_intent_phrases:
            parts.append(sorted(self.matched_intent_phrases)[0])
        if self.matched_entity:
            parts.append(sorted(self.matched_entity)[0])
        if self.matched_location:
            parts.append(sorted(self.matched_location)[0])
        return ' + '.join(parts) if parts else ''


class AhoCorasickMatcher:
    """
    High-performance keyword matcher using Aho-Corasick automaton.
    
    Optimized for:
    - Category-based keyword matching (ACTION, ENTITY, LOCATION)
    - Short-circuit evaluation (exit early if category missing)
    - Scalability to millions of keywords
    - Both word-based and phrase-based keywords
    """
    
    def __init__(self):
        """Initialize the Aho-Corasick matcher"""
        self.root = TrieNode()
        self._built = False
        self._normalizer = TextNormalizer(enable_lemmatization=True)
        
        # Keyword sets by category for quick lookup
        self._action_keywords: Set[str] = set()
        self._intent_phrase_keywords: Set[str] = set()
        self._entity_keywords: Set[str] = set()
        self._location_keywords: Set[str] = set()
        
        # All keywords (normalized)
        self._all_keywords: Dict[str, KeywordCategory] = {}
    
    def add_keyword(self, keyword: str, category: KeywordCategory) -> None:
        """
        Add a keyword to the automaton.
        
        Args:
            keyword: Keyword to add (will be normalized)
            category: Category (ACTION, ENTITY, or LOCATION)
        """
        # Normalize the keyword
        normalized = self._normalizer.normalize_keyword(keyword)
        if not normalized:
            return
        
        # Store in category set
        if category == KeywordCategory.ACTION:
            self._action_keywords.add(normalized)
        elif category == KeywordCategory.INTENT_PHRASE:
            self._intent_phrase_keywords.add(normalized)
        elif category == KeywordCategory.ENTITY:
            self._entity_keywords.add(normalized)
        elif category == KeywordCategory.LOCATION:
            self._location_keywords.add(normalized)
        
        self._all_keywords[normalized] = category
        
        # Add to trie (character by character for phrases)
        node = self.root
        for char in normalized:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
        
        node.is_end = True
        node.output.add((normalized, category))
        
        # Mark as needing rebuild
        self._built = False
    
    def add_keywords_bulk(self, keywords: List[Tuple[str, KeywordCategory]]) -> None:
        """
        Add multiple keywords in bulk.
        
        Args:
            keywords: List of (keyword, category) tuples
        """
        for keyword, category in keywords:
            self.add_keyword(keyword, category)
    
    def build(self) -> None:
        """
        Build the failure links using BFS.
        Must be called after adding all keywords.
        """
        # BFS to build failure links
        queue = deque()
        
        # Initialize depth 1 nodes
        for char, child in self.root.children.items():
            child.failure_link = self.root
            queue.append(child)
        
        # BFS for remaining nodes
        while queue:
            current = queue.popleft()
            
            for char, child in current.children.items():
                queue.append(child)
                
                # Find failure link
                failure = current.failure_link
                while failure and char not in failure.children:
                    failure = failure.failure_link
                
                child.failure_link = failure.children[char] if failure else self.root
                
                # Add outputs from failure link
                if child.failure_link:
                    child.output = child.output.union(child.failure_link.output)
        
        self._built = True
    
    def match(self, text: str, short_circuit: bool = True) -> CategoryMatchResult:
        """
        Match text against all keywords.
        
        Matching Rule: (≥1 ACTION) AND (≥1 ENTITY) AND (≥1 LOCATION)
        
        Args:
            text: Text to match (will be normalized)
            short_circuit: If True, can exit early when all categories matched
        
        Returns:
            CategoryMatchResult with matched status and keywords by category
        """
        if not self._built:
            self.build()
        
        # Normalize text
        normalized_text = self._normalizer.normalize(text)
        if not normalized_text:
            return CategoryMatchResult(matched=False)
        
        # Initialize result
        matched_action: Set[str] = set()
        matched_intent_phrases: Set[str] = set()
        matched_entity: Set[str] = set()
        matched_location: Set[str] = set()
        
        # Aho-Corasick traversal
        node = self.root
        
        for char in normalized_text:
            # Follow failure links until match or root
            while node and char not in node.children:
                node = node.failure_link
            
            if not node:
                node = self.root
                continue
            
            node = node.children[char]
            
            # Check outputs
            for keyword, category in node.output:
                if category == KeywordCategory.ACTION:
                    matched_action.add(keyword)
                elif category == KeywordCategory.INTENT_PHRASE:
                    matched_intent_phrases.add(keyword)
                elif category == KeywordCategory.ENTITY:
                    matched_entity.add(keyword)
                elif category == KeywordCategory.LOCATION:
                    matched_location.add(keyword)
            
            # Short-circuit: exit early if all categories matched
            has_intent = matched_action or matched_intent_phrases
            if short_circuit and has_intent and matched_entity and matched_location:
                return CategoryMatchResult(
                    matched=True,
                    matched_action=matched_action,
                    matched_intent_phrases=matched_intent_phrases,
                    matched_entity=matched_entity,
                    matched_location=matched_location
                )
        
        # Final result: (ACTION OR INTENT_PHRASE) AND ENTITY AND LOCATION
        has_intent = bool(matched_action or matched_intent_phrases)
        matched = bool(has_intent and matched_entity and matched_location)
        
        return CategoryMatchResult(
            matched=matched,
            matched_action=matched_action,
            matched_intent_phrases=matched_intent_phrases,
            matched_entity=matched_entity,
            matched_location=matched_location
        )
    
    def match_category_order(self, text: str) -> CategoryMatchResult:
        """
        Match text with category-wise short-circuit evaluation.
        
        Order: (ACTION OR INTENT_PHRASE) → ENTITY → LOCATION
        If any category fails to match, exit immediately.
        
        This reduces CPU cost significantly for non-matching posts.
        
        Args:
            text: Text to match (will be normalized)
        
        Returns:
            CategoryMatchResult (matched=False if any category missing)
        """
        if not self._built:
            self.build()
        
        # Normalize text once
        normalized_text = self._normalizer.normalize(text)
        if not normalized_text:
            return CategoryMatchResult(matched=False)
        
        # Step 1: Check ACTION keywords
        matched_action = self._match_category_set(normalized_text, self._action_keywords)
        
        # Step 1b: Check INTENT_PHRASE keywords (if no ACTION found)
        matched_intent_phrases = set()
        if not matched_action:
            matched_intent_phrases = self._match_category_set(normalized_text, self._intent_phrase_keywords)
            if not matched_intent_phrases:
                return CategoryMatchResult(matched=False)
        
        # Step 2: Check ENTITY keywords
        matched_entity = self._match_category_set(normalized_text, self._entity_keywords)
        if not matched_entity:
            return CategoryMatchResult(
                matched=False,
                matched_action=matched_action,
                matched_intent_phrases=matched_intent_phrases
            )
        
        # Step 3: Check LOCATION keywords
        matched_location = self._match_category_set(normalized_text, self._location_keywords)
        if not matched_location:
            return CategoryMatchResult(
                matched=False,
                matched_action=matched_action,
                matched_intent_phrases=matched_intent_phrases,
                matched_entity=matched_entity
            )
        
        # All required categories matched!
        return CategoryMatchResult(
            matched=True,
            matched_action=matched_action,
            matched_intent_phrases=matched_intent_phrases,
            matched_entity=matched_entity,
            matched_location=matched_location
        )
    
    def _match_category_set(self, normalized_text: str, keyword_set: Set[str]) -> Set[str]:
        """
        Match normalized text against a set of keywords.
        
        Args:
            normalized_text: Pre-normalized text
            keyword_set: Set of normalized keywords to match
        
        Returns:
            Set of matched keywords
        """
        matched = set()
        
        for keyword in keyword_set:
            if keyword in normalized_text:
                matched.add(keyword)
        
        return matched
    
    def get_keyword_counts(self) -> Dict[str, int]:
        """
        Get count of keywords by category.
        
        Returns:
            Dictionary with counts per category
        """
        return {
            'action': len(self._action_keywords),
            'intent_phrase': len(self._intent_phrase_keywords),
            'entity': len(self._entity_keywords),
            'location': len(self._location_keywords),
            'total': len(self._all_keywords),
        }
    
    def get_keywords_by_category(self, category: KeywordCategory) -> Set[str]:
        """
        Get all keywords for a specific category.
        
        Args:
            category: Category to get keywords for
        
        Returns:
            Set of normalized keywords
        """
        if category == KeywordCategory.ACTION:
            return self._action_keywords.copy()
        elif category == KeywordCategory.INTENT_PHRASE:
            return self._intent_phrase_keywords.copy()
        elif category == KeywordCategory.ENTITY:
            return self._entity_keywords.copy()
        elif category == KeywordCategory.LOCATION:
            return self._location_keywords.copy()
        return set()
    
    def clear(self) -> None:
        """Clear all keywords and reset the automaton"""
        self.root = TrieNode()
        self._built = False
        self._action_keywords.clear()
        self._intent_phrase_keywords.clear()
        self._entity_keywords.clear()
        self._location_keywords.clear()
        self._all_keywords.clear()

