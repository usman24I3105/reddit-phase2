#!/usr/bin/env python3
"""
Run the crawler to fetch posts from the last 2 days with keyword filtering.

This script:
1. Fetches posts from last 48 hours (2 days)
2. Applies high-precision keyword filtering (ACTION + ENTITY + LOCATION)
3. Saves matching posts to database
4. Shows results and analytics

Usage:
    cd core
    python scripts/run_crawler_2days.py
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


def run_crawler_2days():
    """Run crawler for last 2 days with keyword filtering."""
    print("\n" + "=" * 60)
    print("REDDIT CRAWLER - LAST 2 DAYS WITH KEYWORD FILTERING")
    print("=" * 60)
    print(f"Started at: {datetime.now().isoformat()}")
    print("\nMatching Rule: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)")
    print("=" * 60)
    
    # Create pipeline with V3 enhanced keyword filtering (soft-pass mode)
    pipeline = CrawlerPipelineV3(enable_ad_filter=True)
    
    # Temporarily modify fetcher to use 48 hours instead of 12
    original_fetch_all = pipeline.fetcher.fetch_all_configured_subreddits
    
    def fetch_6hours():
        """Fetch posts from last 6 hours (for testing)."""
        all_posts = []
        from src.config.settings import CrawlerConfig
        
        print(f"\nFetching from {len(CrawlerConfig.SUBREDDITS)} subreddits (last 6 hours)...")
        logger.info("Fetching all posts from configured subreddits (last 6 hours)")
        
        for idx, subreddit_name in enumerate(CrawlerConfig.SUBREDDITS, 1):
            try:
                print(f"  [{idx}/{len(CrawlerConfig.SUBREDDITS)}] Fetching r/{subreddit_name}...", end=' ', flush=True)
                posts = pipeline.fetcher.fetch_posts_from_subreddit(
                    subreddit_name=subreddit_name,
                    limit=None,  # No limit
                    sort_by='new',
                    hours_back=6  # Last 6 hours for testing
                )
                all_posts.extend(posts)
                print(f"✓ {len(posts)} posts")
                logger.info(f"Fetched {len(posts)} posts from r/{subreddit_name}")
            except Exception as e:
                print(f"✗ Error: {str(e)[:50]}")
                logger.error(f"Skipping r/{subreddit_name} due to error: {str(e)}")
                continue
        
        print(f"\n✓ Total: {len(all_posts)} posts fetched from all subreddits")
        logger.info(f"Total posts fetched from all subreddits: {len(all_posts)}")
        return all_posts
    
    # Replace the method temporarily
    pipeline.fetcher.fetch_all_configured_subreddits = fetch_6hours
    
    try:
        # Run the pipeline
        print("\n[1/3] Fetching posts from Reddit (last 6 hours)...")
        results = pipeline.run()
        
        # Display results
        print("\n" + "=" * 60)
        print("CRAWL RESULTS")
        print("=" * 60)
        print(f"Total fetched:        {results.get('total_fetched', 0):,}")
        print(f"After ad filter:      {results.get('after_ad_filter', results.get('total_fetched', 0)):,}")
        print(f"Keyword matched:      {results.get('total_matched', 0):,}")
        print(f"  - STRICT (pending_strict): {results.get('strict_matched', 0):,}")
        print(f"  - SOFT (pending_soft):      {results.get('soft_matched', 0):,}")
        print(f"Total discarded:      {results.get('total_discarded', 0):,}")
        print(f"Total saved:          {results.get('total_saved', 0):,}")
        print(f"  - STRICT saved:      {results.get('strict_saved', 0):,}")
        print(f"  - SOFT saved:        {results.get('soft_saved', 0):,}")
        print(f"Duplicates skipped:   {results.get('duplicates_skipped', 0):,}")
        print(f"Drop reasons logged:   {results.get('drop_reasons_logged', 0):,}")
        print(f"Crawl run ID:         {results.get('crawl_run_id', 'N/A')}")
        
        if results.get('total_fetched', 0) > 0:
            match_rate = (results.get('total_matched', 0) / results.get('total_fetched', 1)) * 100
            save_rate = (results.get('total_saved', 0) / results.get('total_fetched', 1)) * 100
            print(f"\nMatch rate:           {match_rate:.2f}%")
            print(f"Save rate:            {save_rate:.2f}%")
        
        print("\n" + "=" * 60)
        print("ENHANCED KEYWORD FILTERING SUMMARY")
        print("=" * 60)
        print("Matching Rule:")
        print("  STRICT: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)")
        print("  SOFT:   (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 LOCATION) AND (weak entity)")
        print("\nFeatures:")
        print("  ✓ INTENT_PHRASE fallback (catches posts without explicit 'buy'/'rent')")
        print("  ✓ Subreddit-based location inference")
        print("  ✓ Soft-pass mode prevents zero-post runs")
        print("  ✓ Drop-reason logging for all discarded posts")
        print("\nQuality over quantity: High precision with zero-post prevention")
        
        # Show keyword stats if available
        stats = pipeline.keyword_filter.get_stats()
        if stats:
            print(f"\nKeywords matched: {len(stats)}")
            # Show top 5 by matched count
            sorted_stats = sorted(stats.items(), key=lambda x: x[1][0], reverse=True)[:5]
            if sorted_stats:
                print("\nTop 5 keywords by matches:")
                for kw, (matched, kept) in sorted_stats:
                    print(f"  - {kw}: {matched} matched, {kept} kept")
        
        print("\n" + "=" * 60)
        print("NEXT STEPS")
        print("=" * 60)
        print("1. View keyword analytics:")
        print("   GET /analytics/keywords")
        print("\n2. View crawl run details:")
        if results.get('crawl_run_id'):
            print(f"   GET /analytics/crawl-runs/{results['crawl_run_id']}/keywords")
        print("\n3. View saved posts:")
        print("   GET /posts")
        print("\n4. View why a post was kept:")
        print("   GET /analytics/posts/{post_id}/keywords")
        
        print("\n" + "=" * 60)
        print("CRAWL COMPLETED")
        print("=" * 60)
        print(f"Completed at: {datetime.now().isoformat()}")
        
        return results
        
    except Exception as e:
        logger.error(f"Crawler failed: {str(e)}", exc_info=True)
        print(f"\n✗ ERROR: {str(e)}")
        raise


if __name__ == '__main__':
    try:
        results = run_crawler_2days()
        sys.exit(0)
    except KeyboardInterrupt:
        print("\n\nCrawler interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nCrawler failed: {str(e)}")
        sys.exit(1)

