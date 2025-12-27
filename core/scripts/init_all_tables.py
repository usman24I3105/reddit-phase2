#!/usr/bin/env python3
"""
Initialize all database tables (posts, keywords, etc.)

This script creates all necessary tables for the crawler system.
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

from src.db.session import init_db, engine
from src.db.base import Base
from src.db.models import Post, Keyword, Comment, PostStatusLog
from src.db.keyword_models import KeywordV2, CrawlRun, KeywordStats, PostKeywordMatch
from src.utils.logging import get_logger

logger = get_logger(__name__)


def main():
    """Initialize all database tables."""
    print("\n" + "=" * 60)
    print("INITIALIZING ALL DATABASE TABLES")
    print("=" * 60)
    
    # Import all models to ensure they're registered with Base
    print("\n[1/2] Registering models...")
    models = [
        Post,
        Keyword,  # Old keyword model (for compatibility)
        Comment,
        PostStatusLog,
        KeywordV2,  # New keyword model
        CrawlRun,
        KeywordStats,
        PostKeywordMatch,
    ]
    
    print(f"  Registered {len(models)} models:")
    for model in models:
        print(f"    - {model.__tablename__}")
    
    # Create all tables
    print("\n[2/2] Creating tables in database...")
    try:
        Base.metadata.create_all(bind=engine)
        print("  ✓ All tables created successfully!")
        
        # Verify tables exist
        from sqlalchemy import inspect
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        
        print(f"\n  Tables in database ({len(existing_tables)}):")
        for table in sorted(existing_tables):
            print(f"    - {table}")
        
        # Check for required tables
        required_tables = ['posts', 'keywords_v2', 'crawl_runs']
        missing = [t for t in required_tables if t not in existing_tables]
        
        if missing:
            print(f"\n  ⚠ Warning: Missing tables: {missing}")
        else:
            print(f"\n  ✓ All required tables present!")
        
    except Exception as e:
        print(f"\n  ✗ Error creating tables: {str(e)}")
        raise
    
    print("\n" + "=" * 60)
    print("DATABASE INITIALIZATION COMPLETE")
    print("=" * 60)
    print(f"\nDatabase location: {engine.url}")


if __name__ == '__main__':
    main()


