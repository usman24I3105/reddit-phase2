#!/usr/bin/env python3
"""Test KeywordFilterV3 with database"""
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
from src.filters.keyword_filter_v3 import KeywordFilterV3, PostStatus

db = SessionLocal()
try:
    print("Testing KeywordFilterV3...")
    
    # Load from database
    filter_v3 = KeywordFilterV3.from_database(db)
    
    print(f"\nKeyword counts: {filter_v3.matcher.get_keyword_counts()}")
    
    # Test posts
    test_posts = [
        {
            "post_id": "test1",
            "title": "Looking for affordable housing in Sacramento",
            "body": "Anyone know where I can find a place to live?",
            "subreddit": "Sacramento",
            "expected_status": PostStatus.PENDING_STRICT,
        },
        {
            "post_id": "test2",
            "title": "Moving to Los Angeles",
            "body": "Need recommendations for neighborhoods",
            "subreddit": "LosAngeles",
            "expected_status": PostStatus.PENDING_SOFT,  # Has intent + location, weak entity
        },
        {
            "post_id": "test3",
            "title": "Buying a house in Sacramento",
            "body": "First time home buyer looking for property",
            "subreddit": "Sacramento",
            "expected_status": PostStatus.PENDING_STRICT,
        },
        {
            "post_id": "test4",
            "title": "Weather in San Francisco",
            "body": "Is it foggy?",
            "subreddit": "SanFrancisco",
            "expected_status": PostStatus.DISCARDED,  # No intent, no entity
        },
    ]
    
    print("\nTesting post matching...")
    for post in test_posts:
        result = filter_v3.match_post(post)
        expected = post["expected_status"]
        status = "✓" if result.status == expected else "✗"
        
        print(f"\n  {status} {post['title'][:50]}")
        print(f"    Expected: {expected.value}, Got: {result.status.value}")
        if result.matched:
            print(f"    Summary: {result.match_summary}")
        else:
            print(f"    Reasons: {result.failed_reasons}")
    
    print("\n✓ Filter V3 test complete!")
    
finally:
    db.close()

