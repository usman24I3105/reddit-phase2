"""
Django REST Framework views for Reddit Crawler API.
Converted from FastAPI routes.
"""
from datetime import datetime
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
from typing import Optional
from src.db.repository import PostRepository
from src.db.session import get_db
from src.db.models import Post, Comment
from src.reddit.commenter import RedditCommenter
from src.reddit.fetcher import RedditFetcher
from src.utils.logging import get_logger

logger = get_logger(__name__)


@api_view(['GET'])
def get_posts(request: Request):
    """
    Get posts with optional filtering.
    Query params:
    - status: Filter by status (pending, in_progress, replied)
    - subreddit: Filter by subreddit
    - limit: Maximum number of posts
    """
    status_filter = request.query_params.get('status')
    subreddit = request.query_params.get('subreddit')
    limit = request.query_params.get('limit')

    if limit:
        try:
            limit = int(limit)
            if limit < 1:
                return Response(
                    {"error": "Limit must be >= 1"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except ValueError:
            return Response(
                {"error": "Limit must be an integer"},
                status=status.HTTP_400_BAD_REQUEST
            )

    db = next(get_db())
    repository = PostRepository(db)

    try:
        if status_filter == 'pending':
            posts = repository.get_pending_posts(limit=limit, subreddit=subreddit)
        elif status_filter:
            query = db.query(Post).filter(Post.status == status_filter)
            if subreddit:
                query = query.filter(Post.subreddit == subreddit)
            query = query.order_by(Post.fetched_at.desc())
            if limit:
                query = query.limit(limit)
            posts = query.all()
        else:
            query = db.query(Post)
            if subreddit:
                query = query.filter(Post.subreddit == subreddit)
            query = query.order_by(Post.fetched_at.desc())
            if limit:
                query = query.limit(limit)
            posts = query.all()

        result = [post.to_dict() for post in posts]
        return Response(result)

    except Exception as e:
        logger.error(f"Error retrieving posts: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to retrieve posts: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def assign_post(request: Request, post_id: str):
    """
    Assign a post to a worker.
    Body: {"worker_id": "worker@example.com"}
    """
    worker_id = request.data.get('worker_id')

    if not worker_id:
        return Response(
            {"error": "worker_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = next(get_db())
    repository = PostRepository(db)

    try:
        success = repository.assign_post(post_id, worker_id)

        if not success:
            return Response(
                {"error": "Post not found or already assigned"},
                status=status.HTTP_404_NOT_FOUND
            )

        logger.info(f"Post {post_id} assigned to {worker_id}")
        return Response({
            "message": "Post assigned successfully",
            "post_id": post_id,
            "assigned_to": worker_id
        })

    except Exception as e:
        logger.error(f"Error assigning post: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to assign post: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def reply_to_post(request: Request, post_id: str):
    """
    Reply to a Reddit post and mark it as replied.
    Body: {
        "comment_text": "Your comment here",
        "worker_id": "worker@example.com"
    }
    """
    comment_text = request.data.get('comment_text')
    worker_id = request.data.get('worker_id')

    if not comment_text:
        return Response(
            {"error": "comment_text is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not worker_id:
        return Response(
            {"error": "worker_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = next(get_db())
    repository = PostRepository(db)

    try:
        # Verify post exists and is assigned to this worker
        post = repository.get_post_by_id(post_id)
        if not post:
            return Response(
                {"error": "Post not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        if post.assigned_to != worker_id:
            return Response(
                {"error": "Post is not assigned to you"},
                status=status.HTTP_403_FORBIDDEN
            )

        # Post comment using RedditCommenter
        commenter = RedditCommenter()
        comment = commenter.post_comment(post_id, comment_text)

        if not comment:
            return Response(
                {"error": "Failed to post comment. Check server logs for details."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Mark post as replied
        repository.mark_replied(post_id, worker_id)

        logger.info(f"Comment posted to post {post_id} by {worker_id}")
        return Response({
            "message": "Comment posted successfully",
            "post_id": post_id,
            "comment_id": comment.id if comment else None
        })

    except Exception as e:
        logger.error(f"Error posting comment: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to post comment: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['GET'])
def get_post_comments(request: Request, post_id: str):
    """
    Get comments for a specific post.
    Query params:
    - limit: Maximum number of comments (default 50)
    - fetch_from_reddit: Fetch fresh comments from Reddit (true/false)
    """
    limit = int(request.query_params.get('limit', 50))
    fetch_from_reddit = request.query_params.get('fetch_from_reddit', 'false').lower() == 'true'

    if limit < 1 or limit > 200:
        return Response(
            {"error": "Limit must be between 1 and 200"},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = next(get_db())
    repository = PostRepository(db)

    try:
        # Verify post exists
        post = repository.get_post_by_id(post_id)
        if not post:
            return Response(
                {"error": "Post not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        comments = []

        if fetch_from_reddit:
            logger.info(f"Fetching fresh comments from Reddit for post {post_id}")
            try:
                fetcher = RedditFetcher()
                reddit_comments = fetcher.fetch_comments_for_post(post_id, limit=limit)
                logger.info(f"Reddit API returned {len(reddit_comments)} comments for post {post_id}")

                # Save comments to database
                for comment_data in reddit_comments:
                    comment_data['reddit_post_id'] = post_id
                    try:
                        comment = repository.create_comment(comment_data)
                        comments.append(comment)
                    except Exception as e:
                        logger.warning(f"Failed to save comment: {str(e)}")
                        comment_dict = comment_data.copy()
                        comment_dict['id'] = 0
                        comment_dict['post_id'] = post.id
                        comments.append(comment_dict)

                logger.info(f"Successfully processed {len(comments)} comments from Reddit")

                if len(comments) == 0:
                    logger.info(f"No comments found on Reddit for post {post_id}")

            except Exception as e:
                logger.error(f"Failed to fetch comments from Reddit: {str(e)}", exc_info=True)
                comments = repository.get_comments_for_post(post_id, limit=limit)
                logger.info(f"Falling back to database: {len(comments)} comments")
                if not comments:
                    comments = []
        else:
            comments = repository.get_comments_for_post(post_id, limit=limit)

        # Convert to response format
        result = []
        for comment in comments:
            try:
                if isinstance(comment, dict):
                    reddit_url = None
                    if comment.get('permalink'):
                        permalink = comment['permalink']
                        if permalink.startswith('http'):
                            reddit_url = permalink
                        else:
                            reddit_url = f"https://reddit.com{permalink}"

                    created_utc_str = None
                    if comment.get('created_utc'):
                        created_utc = comment.get('created_utc')
                        if hasattr(created_utc, 'isoformat'):
                            created_utc_str = created_utc.isoformat()
                        elif isinstance(created_utc, str):
                            created_utc_str = created_utc

                    fetched_at_str = None
                    if comment.get('fetched_at'):
                        fetched_at = comment.get('fetched_at')
                        if hasattr(fetched_at, 'isoformat'):
                            fetched_at_str = fetched_at.isoformat()
                        elif isinstance(fetched_at, str):
                            fetched_at_str = fetched_at

                    result.append({
                        'id': comment.get('id', 0),
                        'reddit_comment_id': comment.get('comment_id'),
                        'post_id': comment.get('post_id', post.id),
                        'reddit_post_id': post_id,
                        'body': comment.get('body'),
                        'author': comment.get('author', '[deleted]'),
                        'upvotes': comment.get('upvotes', 0),
                        'score': comment.get('score', 0),
                        'permalink': comment.get('permalink'),
                        'reddit_url': reddit_url,
                        'created_utc': created_utc_str,
                        'fetched_at': fetched_at_str or datetime.utcnow().isoformat(),
                    })
                else:
                    comment_dict = comment.to_dict()
                    result.append(comment_dict)
            except Exception as e:
                logger.warning(f"Failed to convert comment: {str(e)}")
                continue

        logger.info(f"Returning {len(result)} comments for post {post_id}")
        return Response(result)

    except Exception as e:
        logger.error(f"Error retrieving comments: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to retrieve comments: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()
