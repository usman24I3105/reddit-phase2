"""
Manual crawler trigger for PythonAnywhere deployment.
Since background tasks aren't supported, this provides a synchronous way to run the crawler.
"""
from src.reddit.fetcher import RedditFetcher
from src.filters.keyword_filter import KeywordFilter
from src.db.repository import PostRepository
from src.db.session import get_db
from src.utils.logging import get_logger

logger = get_logger(__name__)


def run_crawler_sync():
    """
    Run the Reddit crawler synchronously.
    Returns a dictionary with the results.
    """
    logger.info("Starting manual crawler run...")

    db = next(get_db())
    repository = PostRepository(db)

    try:
        # Initialize components
        fetcher = RedditFetcher()
        keyword_filter = KeywordFilter(db)

        # Fetch posts
        logger.info("Fetching posts from Reddit...")
        all_posts = fetcher.fetch_posts()
        logger.info(f"Fetched {len(all_posts)} posts from Reddit")

        # Filter posts
        logger.info("Filtering posts by keywords...")
        filtered_posts = keyword_filter.filter_posts(all_posts)
        logger.info(f"Filtered to {len(filtered_posts)} matching posts")

        # Save to database
        saved_count = 0
        for post_data in filtered_posts:
            try:
                repository.create_post(post_data)
                saved_count += 1
            except Exception as e:
                logger.warning(f"Failed to save post: {str(e)}")

        logger.info(f"Saved {saved_count} posts to database")

        result = {
            "total_fetched": len(all_posts),
            "filtered": len(filtered_posts),
            "saved": saved_count,
            "status": "success"
        }

        logger.info(f"Crawler run completed: {result}")
        return result

    except Exception as e:
        logger.error(f"Crawler run failed: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }
    finally:
        db.close()
