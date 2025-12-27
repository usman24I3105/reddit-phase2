#!/usr/bin/env python3
"""Check saved posts in database"""
import os
import sys
from pathlib import Path

script_dir = Path(__file__).resolve().parent
core_dir = script_dir.parent
sys.path.insert(0, str(core_dir))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
import django
django.setup()

from src.db.session import SessionLocal
from src.db.models import Post
from src.db.keyword_models import PostKeywordMatch

db = SessionLocal()
try:
    total_posts = db.query(Post).count()
    pending_posts = db.query(Post).filter(Post.status == 'pending').count()
    posts_with_matches = db.query(PostKeywordMatch).count()
    
    print("\n" + "=" * 60)
    print("DATABASE SUMMARY")
    print("=" * 60)
    print(f"Total posts:           {total_posts:,}")
    print(f"Pending posts:         {pending_posts:,}")
    print(f"Posts with keyword matches: {posts_with_matches:,}")
    
    # Show recent posts
    recent = db.query(Post).order_by(Post.fetched_at.desc()).limit(5).all()
    print("\nRecent posts:")
    for post in recent:
        print(f"  - [{post.id}] {post.title[:60]}... ({post.subreddit})")
        
finally:
    db.close()


