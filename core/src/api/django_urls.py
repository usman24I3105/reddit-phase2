"""
URL routing for Django REST Framework views.
Replaces FastAPI routing.
"""
from django.urls import path
from src.api import django_views, django_auth_views, django_crawler_views, django_keyword_views

urlpatterns = [
    # Auth endpoints
    path('auth/login', django_auth_views.login, name='auth-login'),

    # Posts endpoints
    path('posts', django_views.get_posts, name='posts-list'),
    path('posts/<str:post_id>/assign', django_views.assign_post, name='posts-assign'),
    path('posts/<str:post_id>/reply', django_views.reply_to_post, name='posts-reply'),
    path('posts/<str:post_id>/comments', django_views.get_post_comments, name='posts-comments'),
    path('posts/apply-filter', django_crawler_views.apply_runtime_filter, name='posts-apply-filter'),
    
    # Crawler endpoints
    path('crawler/run', django_crawler_views.run_crawler, name='crawler-run'),
    path('crawler/trigger', django_crawler_views.trigger_crawler, name='crawler-trigger'),
    path('crawler/status', django_crawler_views.get_crawler_status, name='crawler-status'),
    
    # Analytics/Keywords endpoints
    path('analytics/posts/<int:post_id>/keywords', django_keyword_views.get_post_keywords, name='post-keywords'),
]
