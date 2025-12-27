#!/usr/bin/env python3
"""Test keyword repository with SQLite"""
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
from src.db.keyword_models import KeywordCategory
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2

db = SessionLocal()
try:
    repo = KeywordRepositoryV2(db)
    
    print("Testing keyword repository...")
    
    # Test getting keywords by category
    print("\n1. Testing get_normalized_keywords_by_category...")
    action_kws = repo.get_normalized_keywords_by_category(KeywordCategory.ACTION)
    print(f"   ACTION keywords: {len(action_kws)}")
    
    intent_kws = repo.get_normalized_keywords_by_category(KeywordCategory.INTENT_PHRASE)
    print(f"   INTENT_PHRASE keywords: {len(intent_kws)}")
    
    entity_kws = repo.get_normalized_keywords_by_category(KeywordCategory.ENTITY)
    print(f"   ENTITY keywords: {len(entity_kws)}")
    
    location_kws = repo.get_normalized_keywords_by_category(KeywordCategory.LOCATION)
    print(f"   LOCATION keywords: {len(location_kws)}")
    
    # Test get_all_keywords_grouped
    print("\n2. Testing get_all_keywords_grouped...")
    all_kws = repo.get_all_keywords_grouped()
    print(f"   ACTION: {len(all_kws['action'])}")
    print(f"   INTENT_PHRASE: {len(all_kws.get('intent_phrase', set()))}")
    print(f"   ENTITY: {len(all_kws['entity'])}")
    print(f"   LOCATION: {len(all_kws['location'])}")
    
    # Test get_keyword_counts
    print("\n3. Testing get_keyword_counts...")
    counts = repo.get_keyword_counts()
    print(f"   Counts: {counts}")
    
    print("\n✓ All tests passed!")
    
finally:
    db.close()

