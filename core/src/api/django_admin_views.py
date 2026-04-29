from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
from src.db.session import SessionLocal
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
from src.db.keyword_models import KeywordCategory, CrawlRun
from src.db.models import Post
from src.pipeline.crawler_pipeline_v4 import CrawlerPipelineV4
from src.utils.logging import get_logger
from datetime import datetime
import threading

logger = get_logger(__name__)


def check_admin_auth(request: Request) -> bool:
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return False
    
    token = auth_header.replace('Bearer ', '')
    return token.startswith('admin_token_')

_crawler_status = {
    'running': False,
    'last_run': None,
    'error': None
}


@api_view(['GET'])
def get_keywords(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    category_filter = request.query_params.get('category')
    active_only = request.query_params.get('active_only', 'false').lower() == 'true'
    client_id = request.query_params.get('client_id', 'default')
    
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        
        keywords_by_category = {}
        
        for category in KeywordCategory:
            if category_filter and category.value != category_filter:
                continue
            
            keywords = repo.get_keywords_by_category(
                category, 
                client_id=client_id, 
                active_only=active_only
            )
            keywords_by_category[category.value] = [
                {
                    'id': kw.id,
                    'keyword': kw.keyword,
                    'normalized_keyword': kw.normalized_keyword,
                    'category': kw.category,
                    'active': kw.active,
                    'priority': kw.priority,
                    'created_at': kw.created_at.isoformat() if kw.created_at else None,
                }
                for kw in keywords
            ]
        
        counts = repo.get_keyword_counts(client_id=client_id)
        
        return Response({
            'keywords': keywords_by_category,
            'counts': counts,
            'total': counts.get('total', 0)
        })
    
    except Exception as e:
        logger.error(f"Error getting keywords: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get keywords: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def create_keyword(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    keyword_text = request.data.get('keyword')
    category_str = request.data.get('category')
    active = request.data.get('active', True)
    priority = request.data.get('priority', 1)
    client_id = request.data.get('client_id', 'default')
    
    if not keyword_text:
        return Response(
            {"error": "keyword is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not category_str:
        return Response(
            {"error": "category is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        category = KeywordCategory(category_str)
    except ValueError:
        return Response(
            {"error": f"Invalid category. Must be one of: {[c.value for c in KeywordCategory]}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        keyword = repo.create_keyword(keyword_text, category, client_id=client_id, active=active, priority=priority)
        
        return Response({
            'id': keyword.id,
            'keyword': keyword.keyword,
            'normalized_keyword': keyword.normalized_keyword,
            'category': keyword.category,
            'active': keyword.active,
            'priority': keyword.priority,
            'message': 'Keyword created successfully'
        }, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        logger.error(f"Error creating keyword: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to create keyword: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['PUT'])
def update_keyword(request: Request, keyword_id: int):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        keyword = repo.get_keyword_by_id(keyword_id)
        
        if not keyword:
            return Response(
                {"error": "Keyword not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if 'keyword' in request.data:
            keyword.keyword = request.data['keyword']
            from src.keywords.text_normalizer import normalize_text
            keyword.normalized_keyword = normalize_text(request.data['keyword'])
        
        if 'active' in request.data:
            keyword.active = bool(request.data['active'])
        
        if 'priority' in request.data:
            keyword.priority = int(request.data['priority'])
        
        db.commit()
        db.refresh(keyword)
        
        return Response({
            'id': keyword.id,
            'keyword': keyword.keyword,
            'normalized_keyword': keyword.normalized_keyword,
            'category': keyword.category,
            'active': keyword.active,
            'priority': keyword.priority,
            'message': 'Keyword updated successfully'
        })
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating keyword: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to update keyword: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['DELETE'])
def delete_keyword(request: Request, keyword_id: int):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        keyword = repo.get_keyword_by_id(keyword_id)
        
        if not keyword:
            return Response(
                {"error": "Keyword not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        db.delete(keyword)
        db.commit()
        
        return Response({
            'message': 'Keyword deleted successfully',
            'id': keyword_id
        })
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting keyword: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to delete keyword: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def bulk_create_keywords(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    keywords_data = request.data.get('keywords', [])
    client_id = request.data.get('client_id', 'default')
    
    if not keywords_data:
        return Response(
            {"error": "keywords array is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    db = SessionLocal()
    try:
        repo = KeywordRepositoryV2(db)
        
        keyword_tuples = []
        for kw_data in keywords_data:
            keyword_text = kw_data.get('keyword')
            category_str = kw_data.get('category')
            
            if not keyword_text or not category_str:
                continue
            
            try:
                category = KeywordCategory(category_str)
                keyword_tuples.append((keyword_text, category))
            except ValueError:
                continue
        
        if not keyword_tuples:
            return Response(
                {"error": "No valid keywords provided"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_count = repo.create_keywords_bulk(keyword_tuples, client_id=client_id)
        
        return Response({
            'message': f'Created {created_count} keywords',
            'created_count': created_count,
            'total_requested': len(keywords_data)
        }, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        logger.error(f"Error bulk creating keywords: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to create keywords: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def apply_keyword_filter(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    hours_back = request.data.get('hours_back', 168)
    min_score = request.data.get('min_score', 50)
    clear_existing = request.data.get('clear_existing', False)
    client_id = request.data.get('client_id', 'default')
    
    if _crawler_status['running']:
        return Response(
            {"error": "Crawler is already running. Please wait for it to complete."},
            status=status.HTTP_409_CONFLICT
        )
    
    def run_filter_async():
        global _crawler_status
        _crawler_status['running'] = True
        _crawler_status['error'] = None
        
        try:
            db = SessionLocal()
            
            if clear_existing:
                from src.db.models import Post
                from src.db.keyword_models import PostKeywordMatch
                deleted_posts = db.query(Post).delete()
                db.query(PostKeywordMatch).delete()
                db.commit()
                logger.info(f"Cleared {deleted_posts} existing posts")
            
            pipeline = CrawlerPipelineV4(
                client_id=client_id,
                enable_ad_filter=True,
                min_score=min_score
            )
            
            result = pipeline.run(hours_back=hours_back)
            
            _crawler_status['last_run'] = result
            _crawler_status['running'] = False
            
            logger.info(f"Filter applied successfully: {result['total_saved']} posts saved")
            
        except Exception as e:
            _crawler_status['error'] = str(e)
            _crawler_status['running'] = False
            logger.error(f"Error applying filter: {str(e)}", exc_info=True)
        finally:
            if 'db' in locals():
                db.close()
    
    thread = threading.Thread(target=run_filter_async, daemon=True)
    thread.start()
    
    return Response({
        'message': 'Filter process started',
        'hours_back': hours_back,
        'min_score': min_score,
        'clear_existing': clear_existing
    }, status=status.HTTP_202_ACCEPTED)


@api_view(['GET'])
def get_filter_status(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    return Response({
        'running': _crawler_status['running'],
        'last_run': _crawler_status['last_run'],
        'error': _crawler_status['error']
    })


@api_view(['GET'])
def get_time_range_config(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    from src.config.settings import CrawlerConfig, FilterConfig
    
    return Response({
        'default_hours': CrawlerConfig.CRAWL_INTERVAL_HOURS,
        'min_score': FilterConfig.MIN_RELEVANCE_SCORE,
        'available_ranges': {
            '12_hours': 12,
            '24_hours': 24,
            '48_hours': 48,
            '1_week': 168,
            '2_weeks': 336,
            '1_month': 720
        }
    })


@api_view(['POST'])
def update_time_range_config(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    default_hours = request.data.get('default_hours')
    min_score = request.data.get('min_score')
    
    if default_hours is not None:
        from src.config.settings import CrawlerConfig
        CrawlerConfig.CRAWL_INTERVAL_HOURS = int(default_hours)
    
    if min_score is not None:
        from src.config.settings import FilterConfig
        FilterConfig.MIN_RELEVANCE_SCORE = float(min_score)
    
    return Response({
        'message': 'Configuration updated (runtime only)',
        'default_hours': CrawlerConfig.CRAWL_INTERVAL_HOURS if default_hours else None,
        'min_score': FilterConfig.MIN_RELEVANCE_SCORE if min_score else None
    })


@api_view(['GET'])
def get_crawl_history(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    limit = int(request.query_params.get('limit', 20))
    
    db = SessionLocal()
    try:
        crawl_runs = db.query(CrawlRun).order_by(CrawlRun.started_at.desc()).limit(limit).all()
        
        result = []
        for run in crawl_runs:
            try:
                result.append(run.to_dict())
            except Exception as e:
                logger.warning(f"Error serializing crawl run {run.id}: {str(e)}")
                result.append({
                    'id': run.id,
                    'started_at': run.started_at.isoformat() if run.started_at else None,
                    'completed_at': run.completed_at.isoformat() if run.completed_at else None,
                    'status': run.status,
                    'total_fetched': getattr(run, 'total_fetched', 0),
                    'total_saved': getattr(run, 'total_saved', 0),
                    'hours_back': getattr(run, 'hours_back', None),
                    'min_score': getattr(run, 'min_score', None),
                })
        
        return Response({
            'crawl_runs': result,
            'total': len(result)
        })
    
    except Exception as e:
        logger.error(f"Error getting crawl history: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get crawl history: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['GET'])
def get_crawl_posts(request: Request, crawl_id: int):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    db = SessionLocal()
    try:
        crawl_run = db.query(CrawlRun).filter(CrawlRun.id == crawl_id).first()
        if not crawl_run:
            return Response(
                {"error": "Crawl run not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        posts = db.query(Post).filter(Post.crawl_run_id == crawl_id).order_by(Post.created_utc.desc()).all()
        
        return Response({
            'crawl_run': crawl_run.to_dict(),
            'posts': [post.to_dict() for post in posts],
            'total': len(posts)
        })
    
    except Exception as e:
        logger.error(f"Error getting crawl posts: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get crawl posts: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['GET'])
def get_all_posts(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    reply_status = request.query_params.get('reply_status')
    crawl_id = request.query_params.get('crawl_id')
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    limit = int(request.query_params.get('limit', 100))
    offset = int(request.query_params.get('offset', 0))
    
    db = SessionLocal()
    try:
        query = db.query(Post)
        
        if reply_status:
            if reply_status == 'send_dm':
                query = query.filter(Post.reply_status == 'send_dm')
            elif reply_status == 'send_comment':
                query = query.filter(Post.reply_status == 'send_comment')
            elif reply_status == 'not_interesting':
                query = query.filter(Post.reply_status == 'not_interesting')
            elif reply_status == 'pending':
                query = query.filter(Post.reply_status.is_(None))
            elif reply_status == 'replied':
                query = query.filter(Post.reply_status == 'replied')
            elif reply_status == 'not_replied':
                query = query.filter(Post.reply_status == 'not_replied')
        
        if crawl_id:
            query = query.filter(Post.crawl_run_id == int(crawl_id))
        
        if date_from:
            query = query.filter(Post.created_utc >= date_from)
        
        if date_to:
            query = query.filter(Post.created_utc <= date_to)
        
        total = query.count()
        posts = query.order_by(Post.created_utc.desc()).offset(offset).limit(limit).all()
        
        stats = {
            'total': total,
            'send_dm': db.query(Post).filter(Post.reply_status == 'send_dm').count(),
            'send_comment': db.query(Post).filter(Post.reply_status == 'send_comment').count(),
            'not_interesting': db.query(Post).filter(Post.reply_status == 'not_interesting').count(),
            'pending': db.query(Post).filter(Post.reply_status.is_(None)).count(),
            'replied': db.query(Post).filter(Post.reply_status == 'replied').count(),
            'not_replied': db.query(Post).filter(Post.reply_status == 'not_replied').count(),
        }
        
        return Response({
            'posts': [post.to_dict() for post in posts],
            'total': total,
            'limit': limit,
            'offset': offset,
            'stats': stats
        })
    
    except Exception as e:
        logger.error(f"Error getting posts: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get posts: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def update_post_reply_status(request: Request, post_id: int):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    reply_status = request.data.get('reply_status')
    replied_by = request.data.get('replied_by')
    
    valid_statuses = ['send_dm', 'send_comment', 'not_interesting', 'replied', 'not_replied', None]
    if reply_status not in valid_statuses:
        return Response(
            {"error": f"reply_status must be one of: {valid_statuses}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    db = SessionLocal()
    try:
        post = db.query(Post).filter(Post.id == post_id).first()
        
        if not post:
            return Response(
                {"error": "Post not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        post.reply_status = reply_status
        if reply_status:
            post.replied_at = datetime.utcnow()
            post.replied_by = replied_by
        else:
            post.replied_at = None
            post.replied_by = None
        
        db.commit()
        db.refresh(post)
        
        return Response({
            'message': 'Post classified successfully',
            'post': post.to_dict()
        })
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating post status: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to update post status: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def bulk_update_reply_status(request: Request):
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    post_ids = request.data.get('post_ids', [])
    reply_status = request.data.get('reply_status')
    replied_by = request.data.get('replied_by')
    
    if not post_ids:
        return Response(
            {"error": "post_ids is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    valid_statuses = ['send_dm', 'send_comment', 'not_interesting', 'replied', 'not_replied', None]
    if reply_status not in valid_statuses:
        return Response(
            {"error": f"reply_status must be one of: {valid_statuses}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    db = SessionLocal()
    try:
        updated_count = 0
        for post_id in post_ids:
            post = db.query(Post).filter(Post.id == post_id).first()
            if post:
                post.reply_status = reply_status
                if reply_status:
                    post.replied_at = datetime.utcnow()
                    post.replied_by = replied_by
                else:
                    post.replied_at = None
                    post.replied_by = None
                updated_count += 1
        
        db.commit()
        
        return Response({
            'message': f'Updated {updated_count} posts',
            'updated_count': updated_count
        })
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error bulk updating posts: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to update posts: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['GET'])
def get_ai_prompts(request: Request):
    """Get all AI prompt configurations"""
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    db = SessionLocal()
    try:
        from src.db.ai_prompt_models import AIPrompt
        
        prompts = db.query(AIPrompt).all()
        result = {}
        for prompt in prompts:
            result[prompt.prompt_type] = {
                'id': prompt.id,
                'prompt_type': prompt.prompt_type,
                'prompt_content': prompt.prompt_content,
                'description': prompt.description,
                'updated_at': prompt.updated_at.isoformat() if prompt.updated_at else None
            }
        
        return Response(result)
    except Exception as e:
        logger.error(f"Error getting AI prompts: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to get AI prompts: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()


@api_view(['POST'])
def update_ai_prompt(request: Request):
    """Update an AI prompt configuration"""
    if not check_admin_auth(request):
        return Response(
            {"error": "Admin authentication required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    prompt_type = request.data.get('prompt_type')
    prompt_content = request.data.get('prompt_content')
    description = request.data.get('description')
    
    if not prompt_type or not prompt_content:
        return Response(
            {"error": "prompt_type and prompt_content are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    valid_types = ['dm_system', 'dm_user', 'comment_system', 'comment_user']
    if prompt_type not in valid_types:
        return Response(
            {"error": f"prompt_type must be one of: {valid_types}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    db = SessionLocal()
    try:
        from src.db.ai_prompt_models import AIPrompt
        from datetime import datetime
        
        prompt = db.query(AIPrompt).filter(AIPrompt.prompt_type == prompt_type).first()
        
        if prompt:
            prompt.prompt_content = prompt_content
            if description:
                prompt.description = description
            prompt.updated_at = datetime.utcnow()
        else:
            prompt = AIPrompt(
                prompt_type=prompt_type,
                prompt_content=prompt_content,
                description=description or ''
            )
            db.add(prompt)
        
        db.commit()
        db.refresh(prompt)
        
        logger.info(f"Updated AI prompt: {prompt_type}")
        
        return Response({
            "message": "AI prompt updated successfully",
            "prompt": {
                'id': prompt.id,
                'prompt_type': prompt.prompt_type,
                'prompt_content': prompt.prompt_content,
                'description': prompt.description,
                'updated_at': prompt.updated_at.isoformat() if prompt.updated_at else None
            }
        })
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating AI prompt: {str(e)}", exc_info=True)
        return Response(
            {"error": f"Failed to update AI prompt: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    finally:
        db.close()

