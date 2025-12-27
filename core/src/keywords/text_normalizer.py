"""
Text normalization service for keyword matching.

Normalizes text before matching to ensure consistent, high-precision results.

Normalization steps:
1. Lowercase
2. Remove punctuation (except hyphens in compound words)
3. Collapse whitespace
4. Simple lemmatization (optional, via simple suffix rules)
"""
import re
import unicodedata
from typing import Set, List, Optional
from functools import lru_cache


class TextNormalizer:
    """
    High-performance text normalizer for keyword matching.
    
    All normalization is deterministic and auditable.
    """
    
    # Punctuation to remove (keep hyphens for compound words like "first-time")
    PUNCTUATION_PATTERN = re.compile(r'[^\w\s\-]', re.UNICODE)
    
    # Whitespace collapse pattern
    WHITESPACE_PATTERN = re.compile(r'\s+')
    
    # Simple lemmatization rules (suffix → base)
    # Only apply these when they make sense for real estate context
    LEMMA_RULES = {
        'homes': 'home',
        'houses': 'house',
        'apartments': 'apartment',
        'condos': 'condo',
        'condominiums': 'condominium',
        'properties': 'property',
        'units': 'unit',
        'studios': 'studio',
        'townhouses': 'townhouse',
        'townhomes': 'townhome',
        'duplexes': 'duplex',
        'rentals': 'rental',
        'leases': 'lease',
        'buyers': 'buyer',
        'sellers': 'seller',
        'renters': 'renter',
        'relocating': 'relocate',
        'moving': 'move',
        'buying': 'buy',
        'selling': 'sell',
        'renting': 'rent',
        'leasing': 'lease',
        'looking': 'look',
    }
    
    def __init__(self, enable_lemmatization: bool = True):
        """
        Initialize the text normalizer.
        
        Args:
            enable_lemmatization: Whether to apply simple lemmatization rules
        """
        self.enable_lemmatization = enable_lemmatization
    
    def normalize(self, text: str) -> str:
        """
        Normalize text for keyword matching.
        
        Steps:
        1. Convert to lowercase
        2. Normalize unicode (NFC form)
        3. Remove punctuation (keep hyphens)
        4. Collapse whitespace
        5. Apply simple lemmatization (if enabled)
        
        Args:
            text: Raw text to normalize
        
        Returns:
            Normalized text string
        """
        if not text:
            return ''
        
        # Step 1: Lowercase
        normalized = text.lower()
        
        # Step 2: Unicode normalization (NFC form)
        normalized = unicodedata.normalize('NFC', normalized)
        
        # Step 3: Remove punctuation (keep hyphens for compound words)
        normalized = self.PUNCTUATION_PATTERN.sub(' ', normalized)
        
        # Step 4: Collapse whitespace
        normalized = self.WHITESPACE_PATTERN.sub(' ', normalized).strip()
        
        # Step 5: Simple lemmatization (if enabled)
        if self.enable_lemmatization:
            normalized = self._apply_lemmatization(normalized)
        
        return normalized
    
    def normalize_keyword(self, keyword: str) -> str:
        """
        Normalize a keyword for storage/matching.
        Same normalization as text, but preserved for indexing.
        
        Args:
            keyword: Raw keyword to normalize
        
        Returns:
            Normalized keyword string
        """
        return self.normalize(keyword)
    
    def _apply_lemmatization(self, text: str) -> str:
        """
        Apply simple lemmatization rules to text.
        
        Only uses predefined rules - no ML involved.
        This is deterministic and explainable.
        
        Args:
            text: Normalized text
        
        Returns:
            Text with lemmatization applied
        """
        words = text.split()
        lemmatized_words = []
        
        for word in words:
            # Check if word has a known lemma
            lemma = self.LEMMA_RULES.get(word, word)
            lemmatized_words.append(lemma)
        
        return ' '.join(lemmatized_words)
    
    def extract_words(self, text: str) -> Set[str]:
        """
        Extract unique words from normalized text.
        
        Args:
            text: Normalized text
        
        Returns:
            Set of unique words
        """
        if not text:
            return set()
        
        normalized = self.normalize(text)
        return set(normalized.split())
    
    def extract_ngrams(self, text: str, n: int = 2) -> Set[str]:
        """
        Extract n-grams from normalized text.
        Useful for phrase matching.
        
        Args:
            text: Normalized text
            n: Size of n-grams (2 = bigrams, 3 = trigrams)
        
        Returns:
            Set of n-grams as joined strings
        """
        if not text:
            return set()
        
        normalized = self.normalize(text)
        words = normalized.split()
        
        if len(words) < n:
            return set()
        
        ngrams = set()
        for i in range(len(words) - n + 1):
            ngram = ' '.join(words[i:i+n])
            ngrams.add(ngram)
        
        return ngrams


# Singleton instance for convenience
_normalizer = TextNormalizer(enable_lemmatization=True)


def normalize_text(text: str) -> str:
    """
    Convenience function to normalize text using default normalizer.
    
    Args:
        text: Raw text to normalize
    
    Returns:
        Normalized text string
    """
    return _normalizer.normalize(text)


def normalize_keyword(keyword: str) -> str:
    """
    Convenience function to normalize a keyword using default normalizer.
    
    Args:
        keyword: Raw keyword to normalize
    
    Returns:
        Normalized keyword string
    """
    return _normalizer.normalize_keyword(keyword)


@lru_cache(maxsize=10000)
def normalize_cached(text: str) -> str:
    """
    Cached version of normalize for repeated lookups.
    
    Args:
        text: Raw text to normalize
    
    Returns:
        Normalized text string
    """
    return _normalizer.normalize(text)


