#!/usr/bin/env python3
"""
Run the crawler to fetch posts from the last 1 WEEK with keyword filtering.

This script:
1. Fetches posts from last 168 hours (1 week)
2. Applies high-precision keyword filtering (ACTION + ENTITY + LOCATION)
3. Saves matching posts to database
4. Shows results and analytics

Usage:
    cd core
    python scripts/run_crawler_1week.py
"""
import os
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
script_dir = Path(__file__).resolve().parent
core_dir = script_dir.parent
sys.path.insert(0, str(core_dir))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

import django
django.setup()

from src.reddit.fetcher import RedditFetcher
from src.pipeline.crawler_pipeline_v3 import CrawlerPipelineV3
from src.utils.logging import get_logger

logger = get_logger(__name__)

HOURS_BACK = 168  # 1 week = 7 days * 24 hours


def run_crawler_1week():
    """Run crawler for last 1 week with keyword filtering."""
    print("\n" + "=" * 60)
    print("REDDIT CRAWLER - LAST 1 WEEK WITH KEYWORD FILTERING")
    print("=" * 60)
    print(f"Started at: {datetime.now().isoformat()}")
    print(f"Time window: {HOURS_BACK} hours (1 week)")
    print("\nMatching Rule: (>=1 ACTION OR >=1 INTENT_PHRASE) AND (>=1 ENTITY) AND (>=1 LOCATION)")
    print("=" * 60)
    
    # Create pipeline with V3 enhanced keyword filtering
    pipeline = CrawlerPipelineV3(enable_ad_filter=True)
    
    # Temporarily modify fetcher to use 168 hours (1 week)
    original_fetch_all = pipeline.fetcher.fetch_all_configured_subreddits
    
    def fetch_1week():
        """Fetch posts from last 1 week."""
        all_posts = []
        from src.config.settings import CrawlerConfig
        
        print(f"\nFetching from {len(CrawlerConfig.SUBREDDITS)} subreddits (last {HOURS_BACK} hours / 1 week)...")
        logger.info(f"Fetching all posts from configured subreddits (last {HOURS_BACK} hours)")
        
        for idx, subreddit_name in enumerate(CrawlerConfig.SUBREDDITS, 1):
            try:
                print(f"  [{idx}/{len(CrawlerConfig.SUBREDDITS)}] Fetching r/{subreddit_name}...", end=' ', flush=True)
                posts = pipeline.fetcher.fetch_posts_from_subreddit(
                    subreddit_name=subreddit_name,
                    limit=None,  # No limit - get all posts
                    sort_by='new',
                    hours_back=HOURS_BACK  # Last 168 hours (1 week)
                )
                all_posts.extend(posts)
                print(f"[OK] {len(posts)} posts")
                logger.info(f"Fetched {len(posts)} posts from r/{subreddit_name}")
            except Exception as e:
                print(f"[ERROR] {str(e)[:50]}")
                logger.error(f"Skipping r/{subreddit_name} due to error: {str(e)}")
                continue
        
        print(f"\n[OK] Total: {len(all_posts)} posts fetched from all subreddits")
        logger.info(f"Total posts fetched from all subreddits: {len(all_posts)}")
        return all_posts
    
    # Replace fetch method temporarily
    pipeline.fetcher.fetch_all_configured_subreddits = fetch_1week
    
    # Run the pipeline
    try:
        results = pipeline.run()
        
        print("\n" + "=" * 60)
        print("CRAWL RESULTS")
        print("=" * 60)
        print(f"Posts Fetched:     {results.get('posts_fetched', 0)}")
        print(f"Posts After Filter: {results.get('posts_passed_filter', 0)}")
        print(f"Duplicates Skipped: {results.get('duplicates_skipped', 0)}")
        print(f"Posts Saved:       {results.get('posts_saved', 0)}")
        print("=" * 60)
        
        # Show sample of saved posts
        from src.db.session import get_db
        from src.db.models import Post
        from sqlalchemy import desc
        
        db = next(get_db())
        recent_posts = db.query(Post).order_by(desc(Post.fetched_at)).limit(10).all()
        
        if recent_posts:
            print("\nSAMPLE OF SAVED POSTS:")
            print("-" * 60)
            for i, post in enumerate(recent_posts, 1):
                print(f"{i}. [{post.subreddit}] {post.title[:60]}...")
                print(f"   Status: {post.status} | Score: {post.score} | Comments: {post.comments}")
            print("-" * 60)
        
        db.close()
        
        return results
        
    except Exception as e:
        logger.error(f"Crawler failed: {str(e)}", exc_info=True)
        print(f"\n❌ ERROR: {str(e)}")
        raise
    finally:
        # Restore original fetch method
        pipeline.fetcher.fetch_all_configured_subreddits = original_fetch_all


if __name__ == "__main__":
    try:
        run_crawler_1week()
        print("\n[OK] Crawler completed successfully!")
    except KeyboardInterrupt:
        print("\n\n[ERROR] Crawler interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n[ERROR] Crawler failed: {str(e)}")
        sys.exit(1)

