"""
Reddit post fetching service using RapidAPI.
"""
from typing import List, Dict, Any, Optional
import requests
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from ..config.settings import CrawlerConfig, RapidAPIConfig
from ..utils.logging import get_logger
from ..utils.exceptions import RedditAPIException

logger = get_logger(__name__)


class RapidAPIFetcher:
    """Fetches posts from Reddit subreddits using RapidAPI"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the fetcher.
        
        Args:
            api_key: Optional RapidAPI key (uses config if not provided)
        """
        self.api_key = api_key or RapidAPIConfig.RAPIDAPI_KEY
        self.host = RapidAPIConfig.RAPIDAPI_HOST
        
        if not self.api_key:
            raise ValueError("RAPIDAPI_KEY not configured")
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make a request to RapidAPI.

        Args:
            endpoint: API endpoint
            params: Query parameters

        Returns:
            JSON response

        Raises:
            RedditAPIException: If request fails
        """
        url = f"https://{self.host}/{endpoint}"
        headers = {
            "Content-Type": "application/json",
            "x-rapidapi-host": self.host,
            "x-rapidapi-key": self.api_key
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"RapidAPI request failed: {str(e)}")
            raise RedditAPIException(f"RapidAPI request failed: {str(e)}")
    
    def fetch_posts_from_subreddit(
        self, 
        subreddit_name: str, 
        limit: Optional[int] = None,
        sort_by: str = 'new',
        hours_back: int = 12
    ) -> List[Dict[str, Any]]:
        """
        Fetch posts from a specific subreddit using RapidAPI.
        
        Args:
            subreddit_name: Name of the subreddit
            limit: Maximum number of posts to fetch
            sort_by: Sort order ('new', 'hot', 'top')
            hours_back: Only fetch posts from last N hours
        
        Returns:
            List of normalized post dictionaries
        
        Raises:
            RedditAPIException: If fetching fails
        """
        try:
            # Using Reddit API through RapidAPI
            # Based on the API documentation, try different endpoint formats
            # Common endpoints: getSubredditPosts, getPostsBySubreddit, subreddit/posts
            params = {
                'subreddit': subreddit_name,
                'sort': sort_by,
                'limit': limit or 100
            }

            logger.info(f"Fetching posts from r/{subreddit_name} via RapidAPI")
            # Try multiple possible endpoints
            endpoints_to_try = [
                "getSubredditPosts",
                "getPostsBySubreddit",
                f"subreddit/{subreddit_name}/posts",
                f"r/{subreddit_name}/{sort_by}"
            ]

            for endpoint in endpoints_to_try:
                try:
                    data = self._make_request(endpoint, params)
                    logger.info(f"Successfully fetched using endpoint: {endpoint}")
                    break
                except RedditAPIException as e:
                    logger.debug(f"Endpoint {endpoint} failed: {str(e)}")
                    if endpoint == endpoints_to_try[-1]:
                        raise
                    continue
            
            # Normalize the response
            normalized_posts = []
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)

            # Handle response format: {'success': True, 'data': {'posts': [...]}}
            if isinstance(data, dict) and 'success' in data and data.get('success'):
                posts_data = data.get('data', {}).get('posts', [])
            elif isinstance(data, dict) and 'data' in data:
                # Try nested structure
                if isinstance(data['data'], dict) and 'children' in data['data']:
                    posts_data = data['data'].get('children', [])
                elif isinstance(data['data'], list):
                    posts_data = data['data']
                else:
                    posts_data = []
            elif isinstance(data, list):
                posts_data = data
            else:
                posts_data = []
            
            for post_data in posts_data:
                try:
                    if isinstance(post_data, dict) and 'data' in post_data:
                        post_info = post_data['data']
                    else:
                        post_info = post_data
                    
                    normalized = self._normalize_post(post_info, subreddit_name)
                    
                    # Filter by time
                    post_time = normalized.get('created_utc')
                    if post_time and post_time < cutoff_time:
                        continue
                    
                    normalized_posts.append(normalized)
                except Exception as e:
                    logger.debug(f"Failed to normalize post: {str(e)}")
                    continue
            
            logger.info(f"Fetched {len(normalized_posts)} posts from r/{subreddit_name} via RapidAPI")
            return normalized_posts
            
        except Exception as e:
            logger.error(f"Failed to fetch posts from r/{subreddit_name}: {str(e)}")
            raise RedditAPIException(f"Failed to fetch posts: {str(e)}")
    
    def fetch_all_configured_subreddits(
        self,
        hours_back: int = 12,
        max_workers: int = 8
    ) -> List[Dict[str, Any]]:
        """
        Fetch posts from all configured subreddits in parallel.
        
        Args:
            hours_back: Number of hours to look back
            max_workers: Maximum number of parallel threads
        
        Returns:
            List of all normalized posts from all subreddits
        """
        subreddits = CrawlerConfig.SUBREDDITS
        logger.info(f"Fetching posts from {len(subreddits)} subreddits via RapidAPI (last {hours_back} hours)")
        
        all_posts = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_subreddit = {
                executor.submit(
                    self.fetch_posts_from_subreddit,
                    subreddit_name=subreddit_name,
                    limit=None,
                    sort_by='new',
                    hours_back=hours_back
                ): subreddit_name
                for subreddit_name in subreddits
            }
            
            for future in as_completed(future_to_subreddit):
                subreddit_name = future_to_subreddit[future]
                try:
                    posts = future.result()
                    all_posts.extend(posts)
                    logger.info(f"[OK] r/{subreddit_name}: {len(posts)} posts")
                except RedditAPIException as e:
                    logger.error(f"[ERROR] r/{subreddit_name}: {str(e)}")
                    continue
                except Exception as e:
                    logger.error(f"[ERROR] r/{subreddit_name}: Unexpected error: {str(e)}")
                    continue
        
        logger.info(f"Total posts fetched from all subreddits via RapidAPI: {len(all_posts)}")
        return all_posts
    
    def _normalize_post(self, post_data: Dict[str, Any], subreddit_name: str) -> Dict[str, Any]:
        """
        Normalize a Reddit post to a standard dictionary format.
        
        Args:
            post_data: Raw post data from RapidAPI
            subreddit_name: Name of the subreddit
        
        Returns:
            Normalized post dictionary
        """
        # Get post body (selftext)
        body = post_data.get('selftext', '') or ''
        
        # Get engagement metrics
        upvotes = post_data.get('score', 0) or 0
        num_comments = post_data.get('num_comments', 0) or 0
        
        # Get permalink
        permalink = post_data.get('permalink', '')
        
        # Get created datetime
        created_utc = post_data.get('created_utc')
        if created_utc:
            created_utc = datetime.utcfromtimestamp(created_utc)
        else:
            created_utc = datetime.utcnow()
        
        return {
            'post_id': post_data.get('id', ''),
            'subreddit': subreddit_name,
            'title': post_data.get('title', ''),
            'body': body,
            'author': post_data.get('author', '') or '[deleted]',
            'permalink': permalink,
            'url': post_data.get('url', ''),
            'upvotes': upvotes,
            'num_comments': num_comments,
            'score': post_data.get('score', 0) or 0,
            'created_utc': created_utc,
            'is_self': post_data.get('is_self', False),
            'over_18': post_data.get('over_18', False),
            'fetched_at': datetime.utcnow(),
        }
