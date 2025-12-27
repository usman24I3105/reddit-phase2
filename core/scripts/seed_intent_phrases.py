#!/usr/bin/env python3
"""
Seed INTENT_PHRASE keywords and expand ENTITY keywords.

INTENT_PHRASE keywords catch posts that don't explicitly say "buy" or "rent"
but still show real estate intent.

Expanded ENTITY keywords add safe real-estate terms.
"""
import os
import sys
from pathlib import Path

script_dir = Path(__file__).resolve().parent
core_dir = script_dir.parent
sys.path.insert(0, str(core_dir))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
import django
django.setup()

from src.db.session import SessionLocal
from src.db.keyword_models import KeywordV2, KeywordCategory
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
from src.utils.logging import get_logger

logger = get_logger(__name__)


# INTENT_PHRASE keywords (catch posts without explicit ACTION words)
INTENT_PHRASE_KEYWORDS = [
    # Looking/searching phrases
    "looking for",
    "looking to",
    "anyone know",
    "anyone have",
    "any recommendations",
    "recommend",
    "suggestions",
    "need help finding",
    "help me find",
    "where can i find",
    "where should i",
    "what are the best",
    "best place to",
    "best area to",
    
    # Housing assistance phrases
    "affordable housing",
    "low income housing",
    "senior housing",
    "section 8",
    "housing assistance",
    "rental assistance",
    "housing voucher",
    "subsidized housing",
    
    # Moving/relocation phrases (without explicit "moving to")
    "planning to move",
    "considering moving",
    "thinking of moving",
    "should i move",
    "is it worth moving",
    "anyone moved",
    "tips for moving",
    "moving advice",
    
    # Living/lifestyle phrases
    "what is it like",
    "is it a good place",
    "good place to live",
    "quality of life",
    "cost of living",
    "can i afford",
    "things to know",
    "what do you wish",
    "pros and cons",
    
    # Research phrases
    "any advice",
    "any tips",
    "help me decide",
    "should i",
    "is it worth",
    "worth it",
    "honest opinions",
    "reality check",
    "what would you do",
    
    # Comparison phrases
    "vs",
    "compared to",
    "better than",
    "difference between",
    
    # Question phrases
    "how much",
    "how expensive",
    "what are",
    "what is",
    "which",
    "where",
]


# Expanded safe ENTITY keywords
EXPANDED_ENTITY_KEYWORDS = [
    # Safe real-estate terms
    "housing",
    "accommodation",
    "rental",
    "place to live",
    "living space",
    "residence",
    "dwelling",
    
    # Already have these, but ensuring they're present:
    # "house", "home", "apartment", "condo", "property", etc.
]


def seed_intent_phrases_and_expand_entities(client_id: str = 'default'):
    """Seed INTENT_PHRASE keywords and expand ENTITY keywords."""
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        
        # Seed INTENT_PHRASE keywords
        intent_phrase_tuples = [
            (kw, KeywordCategory.INTENT_PHRASE) for kw in INTENT_PHRASE_KEYWORDS
        ]
        
        print(f"\nSeeding {len(intent_phrase_tuples)} INTENT_PHRASE keywords...")
        created_intent = repo.create_keywords_bulk(intent_phrase_tuples, client_id=client_id)
        print(f"Created {created_intent} new INTENT_PHRASE keywords")
        
        # Expand ENTITY keywords
        entity_tuples = [
            (kw, KeywordCategory.ENTITY) for kw in EXPANDED_ENTITY_KEYWORDS
        ]
        
        print(f"\nAdding {len(entity_tuples)} expanded ENTITY keywords...")
        created_entity = repo.create_keywords_bulk(entity_tuples, client_id=client_id)
        print(f"Created {created_entity} new ENTITY keywords")
        
        # Get final counts
        counts = repo.get_keyword_counts(client_id=client_id)
        
        print("\n" + "=" * 60)
        print("FINAL KEYWORD COUNTS")
        print("=" * 60)
        print(f"ACTION:        {counts.get('action', 0):,}")
        print(f"INTENT_PHRASE: {counts.get('intent_phrase', 0):,}")
        print(f"ENTITY:        {counts.get('entity', 0):,}")
        print(f"LOCATION:      {counts.get('location', 0):,}")
        print(f"TOTAL:         {counts.get('total', 0):,}")
        
        return counts
        
    finally:
        db.close()


if __name__ == '__main__':
    print("=" * 60)
    print("SEEDING INTENT_PHRASE KEYWORDS AND EXPANDING ENTITY KEYWORDS")
    print("=" * 60)
    
    seed_intent_phrases_and_expand_entities()
    
    print("\n" + "=" * 60)
    print("SEEDING COMPLETE")
    print("=" * 60)


