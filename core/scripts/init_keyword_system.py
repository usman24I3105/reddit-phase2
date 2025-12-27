#!/usr/bin/env python3
"""
Initialize the keyword filtering system.

This script:
1. Creates the keyword_v2 database tables
2. Seeds keywords from the provided files
3. Verifies the setup

Usage:
    cd core
    python scripts/init_keyword_system.py
    python scripts/init_keyword_system.py --places-file ../keywords/places_california_complete_v2.txt
    python scripts/init_keyword_system.py --dry-run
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

import django
django.setup()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Initialize keyword filtering system")
    parser.add_argument(
        '--places-file',
        default=str(core_dir.parent / 'keywords' / 'places_california_complete_v2.txt'),
        help='Path to places file'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without making changes'
    )
    parser.add_argument(
        '--client-id',
        default='default',
        help='Client identifier'
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("KEYWORD FILTERING SYSTEM INITIALIZATION")
    print("=" * 60)
    
    # Step 1: Create database tables
    print("\n[1/3] Creating database tables...")
    
    from src.db.session import engine
    from src.db.keyword_models import Base
    
    if args.dry_run:
        print("  [DRY RUN] Would create tables: keywords_v2, crawl_runs, keyword_stats, post_keyword_matches")
    else:
        Base.metadata.create_all(bind=engine)
        print("  ✓ Tables created successfully")
    
    # Step 2: Seed keywords
    print("\n[2/3] Seeding keywords...")
    print(f"  Places file: {args.places_file}")
    print(f"  File exists: {os.path.exists(args.places_file)}")
    
    from src.db.session import SessionLocal
    from src.keywords.seed_keywords import seed_keywords
    
    db = SessionLocal()
    try:
        counts = seed_keywords(
            db_session=db,
            places_file=args.places_file,
            dry_run=args.dry_run,
            client_id=args.client_id
        )
    finally:
        db.close()
    
    # Step 3: Verify setup
    print("\n[3/3] Verifying setup...")
    
    if args.dry_run:
        print("  [DRY RUN] Would verify keyword counts")
    else:
        from src.db.session import SessionLocal
        from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
        
        db = SessionLocal()
        try:
            repo = KeywordRepositoryV2(db)
            counts = repo.get_keyword_counts(client_id=args.client_id)
            
            print(f"\n  Final keyword counts:")
            print(f"    ACTION:   {counts.get('action', 0):,}")
            print(f"    ENTITY:   {counts.get('entity', 0):,}")
            print(f"    LOCATION: {counts.get('location', 0):,}")
            print(f"    TOTAL:    {counts.get('total', 0):,}")
            
            # Check minimum requirements
            min_action = 50
            min_entity = 20
            min_location = 100
            
            if counts.get('action', 0) >= min_action and \
               counts.get('entity', 0) >= min_entity and \
               counts.get('location', 0) >= min_location:
                print(f"\n  ✓ Setup verified successfully!")
            else:
                print(f"\n  ⚠ Warning: Keyword counts below recommended minimums")
                print(f"    Recommended: ACTION≥{min_action}, ENTITY≥{min_entity}, LOCATION≥{min_location}")
        finally:
            db.close()
    
    print("\n" + "=" * 60)
    print("INITIALIZATION COMPLETE")
    print("=" * 60)
    
    print("\n📋 NEXT STEPS:")
    print("  1. Run the crawler to test filtering:")
    print("     POST /admin/run-crawler")
    print("")
    print("  2. Check keyword analytics:")
    print("     GET /analytics/keywords")
    print("")
    print("  3. View post match details:")
    print("     GET /analytics/posts/{post_id}/keywords")
    print("")
    print("  4. Manage keywords:")
    print("     GET /keywords")
    print("     POST /keywords")
    print("     PATCH /keywords/{id}")
    print("")


if __name__ == '__main__':
    main()


