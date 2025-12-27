#!/usr/bin/env python3
"""Add matched_intent_phrases column to post_keyword_matches table"""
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
from sqlalchemy import text

db = SessionLocal()
try:
    # Check if column already exists
    result = db.execute(text("PRAGMA table_info(post_keyword_matches)"))
    columns = [row[1] for row in result.fetchall()]
    
    if 'matched_intent_phrases' in columns:
        print("Column 'matched_intent_phrases' already exists")
    else:
        # Add column
        db.execute(text("ALTER TABLE post_keyword_matches ADD COLUMN matched_intent_phrases TEXT DEFAULT '[]'"))
        db.commit()
        print("Column 'matched_intent_phrases' added successfully")
finally:
    db.close()

