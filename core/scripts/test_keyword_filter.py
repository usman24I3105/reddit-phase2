#!/usr/bin/env python3
"""
Test the keyword filtering system.

This script tests:
1. Text normalization
2. Keyword matching (ACTION, ENTITY, LOCATION)
3. Category-based short-circuit logic
4. Filter results

Usage:
    cd core
    python scripts/test_keyword_filter.py
"""
import os
import sys
from pathlib import Path

# Add parent directory to path
script_dir = Path(__file__).resolve().parent
core_dir = script_dir.parent
sys.path.insert(0, str(core_dir))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')


def test_text_normalizer():
    """Test text normalization."""
    print("\n" + "=" * 60)
    print("TEST: Text Normalizer")
    print("=" * 60)
    
    from src.keywords.text_normalizer import TextNormalizer, normalize_text
    
    normalizer = TextNormalizer()
    
    test_cases = [
        ("Hello World!", "hello world"),
        ("Buy a HOUSE in Sacramento!!!", "buy a house in sacramento"),
        ("First-time homebuyer", "first-time homebuyer"),
        ("Moving   to   LA", "move to la"),  # Lemmatization: moving -> move
        ("Looking for apartments", "look for apartment"),  # Lemmatization
        ("$500,000 home", "500 000 home"),  # Commas become spaces
    ]
    
    passed = 0
    for input_text, expected in test_cases:
        result = normalizer.normalize(input_text)
        status = "✓" if result == expected else "✗"
        if result == expected:
            passed += 1
        print(f"  {status} '{input_text}' -> '{result}' (expected: '{expected}')")
    
    print(f"\nPassed: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def test_aho_corasick_matcher():
    """Test Aho-Corasick keyword matching."""
    print("\n" + "=" * 60)
    print("TEST: Aho-Corasick Matcher")
    print("=" * 60)
    
    from src.keywords.aho_corasick_matcher import AhoCorasickMatcher, KeywordCategory
    
    matcher = AhoCorasickMatcher()
    
    # Add test keywords
    action_keywords = ["buy a house", "moving to", "looking to rent", "relocating"]
    entity_keywords = ["house", "apartment", "condo", "property"]
    location_keywords = ["sacramento", "los angeles", "san francisco", "bay area"]
    
    for kw in action_keywords:
        matcher.add_keyword(kw, KeywordCategory.ACTION)
    for kw in entity_keywords:
        matcher.add_keyword(kw, KeywordCategory.ENTITY)
    for kw in location_keywords:
        matcher.add_keyword(kw, KeywordCategory.LOCATION)
    
    matcher.build()
    
    counts = matcher.get_keyword_counts()
    print(f"\nLoaded keywords: {counts}")
    
    # Test cases
    test_cases = [
        # (text, should_match, description)
        (
            "I'm thinking of buying a house in Sacramento",
            True,
            "All 3 categories present"
        ),
        (
            "Moving to San Francisco, looking for an apartment",
            True,
            "ACTION + ENTITY + LOCATION"
        ),
        (
            "I want to buy a house",
            False,
            "Missing LOCATION"
        ),
        (
            "Sacramento is a nice city",
            False,
            "Missing ACTION and ENTITY"
        ),
        (
            "I'm relocating to Los Angeles and need a condo",
            True,
            "All 3 categories"
        ),
        (
            "Looking to rent a property in the Bay Area",
            True,
            "All 3 categories"
        ),
    ]
    
    passed = 0
    for text, expected, description in test_cases:
        result = matcher.match(text)
        status = "✓" if result.matched == expected else "✗"
        if result.matched == expected:
            passed += 1
        
        print(f"\n  {status} {description}")
        print(f"    Text: '{text[:60]}...' " if len(text) > 60 else f"    Text: '{text}'")
        print(f"    Expected: {expected}, Got: {result.matched}")
        print(f"    ACTION: {result.matched_action}")
        print(f"    ENTITY: {result.matched_entity}")
        print(f"    LOCATION: {result.matched_location}")
    
    print(f"\nPassed: {passed}/{len(test_cases)}")
    return passed == len(test_cases)


def test_keyword_filter_v2():
    """Test the full keyword filter."""
    print("\n" + "=" * 60)
    print("TEST: KeywordFilterV2")
    print("=" * 60)
    
    from src.filters.keyword_filter_v2 import KeywordFilterV2
    
    # Create filter with test keywords
    action_keywords = {
        "buy a house", "buying", "moving to", "relocating", "looking to rent",
        "first time home buyer", "mortgage", "down payment"
    }
    entity_keywords = {
        "house", "home", "apartment", "condo", "property", "townhouse",
        "real estate"
    }
    location_keywords = {
        "sacramento", "los angeles", "san francisco", "bay area", "orange county",
        "silicon valley", "san diego", "california", "la", "sf"
    }
    
    filter_v2 = KeywordFilterV2(
        action_keywords=action_keywords,
        entity_keywords=entity_keywords,
        location_keywords=location_keywords
    )
    
    print(f"\nKeyword counts: {filter_v2.get_keyword_counts()}")
    
    # Test posts
    test_posts = [
        {
            "post_id": "test1",
            "title": "Buying a house in Sacramento - need advice",
            "body": "First time home buyer looking for a property in the Sacramento area",
            "expected": True,
            "description": "High intent California buyer"
        },
        {
            "post_id": "test2",
            "title": "Moving to Los Angeles",
            "body": "Relocating for work, need a 2 bedroom apartment near downtown LA",
            "expected": True,
            "description": "Renter relocating to LA"
        },
        {
            "post_id": "test3",
            "title": "Best neighborhoods in Austin?",
            "body": "Looking to buy a house in Austin TX",
            "expected": False,
            "description": "Wrong state (Texas)"
        },
        {
            "post_id": "test4",
            "title": "San Francisco weather",
            "body": "Is SF foggy all year round?",
            "expected": False,
            "description": "Not real estate related"
        },
        {
            "post_id": "test5",
            "title": "Real estate in Orange County",
            "body": "Thinking about buying a condo. Down payment saved, got mortgage preapproval",
            "expected": True,
            "description": "High intent buyer in OC"
        },
    ]
    
    passed = 0
    for post in test_posts:
        result = filter_v2.match_post(post)
        expected = post["expected"]
        status = "✓" if result.matched == expected else "✗"
        if result.matched == expected:
            passed += 1
        
        print(f"\n  {status} {post['description']}")
        print(f"    Title: '{post['title'][:50]}'")
        print(f"    Expected: {expected}, Got: {result.matched}")
        if result.matched:
            print(f"    Summary: {result.match_summary}")
        else:
            print(f"    Rejection: {result.rejection_reason}")
    
    print(f"\nPassed: {passed}/{len(test_posts)}")
    return passed == len(test_posts)


def test_filter_batch():
    """Test batch filtering."""
    print("\n" + "=" * 60)
    print("TEST: Batch Filtering")
    print("=" * 60)
    
    from src.filters.keyword_filter_v2 import KeywordFilterV2
    
    # Create filter with minimal keywords for testing
    filter_v2 = KeywordFilterV2(
        action_keywords={"buy", "rent", "moving to"},
        entity_keywords={"house", "apartment"},
        location_keywords={"sacramento", "la"}
    )
    
    # Test batch
    posts = [
        {"post_id": "1", "title": "Buy house in Sacramento", "body": ""},
        {"post_id": "2", "title": "Rent apartment in LA", "body": ""},
        {"post_id": "3", "title": "Moving to Texas", "body": "Looking for house"},  # Wrong location
        {"post_id": "4", "title": "Nice weather today", "body": ""},  # No keywords
        {"post_id": "5", "title": "Moving to Sacramento", "body": "Need an apartment"},
    ]
    
    filtered, results = filter_v2.filter_posts(posts)
    
    print(f"\n  Input posts: {len(posts)}")
    print(f"  Filtered posts: {len(filtered)}")
    print(f"  Acceptance rate: {len(filtered)/len(posts)*100:.1f}%")
    
    expected_ids = {"1", "2", "5"}
    actual_ids = {p["post_id"] for p in filtered}
    
    print(f"\n  Expected IDs: {expected_ids}")
    print(f"  Actual IDs: {actual_ids}")
    
    passed = expected_ids == actual_ids
    print(f"\n  {'✓' if passed else '✗'} Batch filtering {'passed' if passed else 'failed'}")
    
    return passed


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("KEYWORD FILTERING SYSTEM TESTS")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(("Text Normalizer", test_text_normalizer()))
    results.append(("Aho-Corasick Matcher", test_aho_corasick_matcher()))
    results.append(("KeywordFilterV2", test_keyword_filter_v2()))
    results.append(("Batch Filtering", test_filter_batch()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED ✓")
    else:
        print("SOME TESTS FAILED ✗")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

