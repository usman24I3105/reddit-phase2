# Django System Structure Analysis

## ✅ System Status: RUNNING

**Server:** http://localhost:8000

## Project Structure

```
core/
├── manage.py                    # Django management script
├── core/
│   ├── settings.py             # Django settings
│   ├── urls.py                 # Main URL routing
│   └── django_api_views.py     # Additional Django views
├── src/
│   ├── api/
│   │   ├── django_views.py           # Posts API views
│   │   ├── django_auth_views.py      # Authentication views
│   │   ├── django_crawler_views.py   # Crawler trigger/status views
│   │   ├── django_keyword_views.py   # Keyword analytics views
│   │   └── django_urls.py            # API URL routing
│   ├── db/
│   │   ├── models.py                  # SQLAlchemy Post/Comment models
│   │   ├── keyword_models.py          # Keyword filtering models
│   │   └── session.py                 # Database session management
│   ├── filters/
│   │   └── keyword_filter_v3.py      # Enhanced keyword filtering
│   ├── pipeline/
│   │   └── crawler_pipeline_v3.py    # Main crawler pipeline
│   └── keywords/
│       ├── keyword_repository_v2.py   # Keyword database operations
│       └── aho_corasick_matcher.py    # High-performance keyword matching
├── static/
│   ├── index.html              # Frontend SPA
│   ├── js/
│   │   ├── app.js              # Main application
│   │   ├── api.js              # API client
│   │   ├── components.js       # UI components
│   │   └── router.js           # Client-side routing
│   └── styles.css              # Styling
└── scripts/
    ├── run_crawler_2days.py    # Manual crawler script
    └── init_all_tables.py      # Database initialization
```

## API Endpoints (Django REST Framework)

### Authentication
- `POST /api/auth/login` - User login

### Posts
- `GET /api/posts` - Get all posts (with optional filters)
- `POST /api/posts/<post_id>/assign` - Assign post to worker
- `POST /api/posts/<post_id>/reply` - Reply to post
- `GET /api/posts/<post_id>/comments` - Get post comments

### Crawler
- `POST /api/crawler/trigger` - Trigger crawler with custom time
- `GET /api/crawler/status` - Get crawler status

### Analytics/Keywords
- `GET /api/analytics/posts/<post_id>/keywords` - Get matched keywords for post

### Admin
- `GET /health` - Health check
- `POST /admin/run-crawler` - Manual crawler trigger (legacy)
- `GET /admin/scheduler/status` - Scheduler status

## Database Structure

### Main Tables
- `posts` - Reddit posts (status: pending_strict, pending_soft, etc.)
- `comments` - Post comments
- `post_status_logs` - Status change audit trail

### Keyword Filtering Tables
- `keywords_v2` - Keyword definitions (ACTION, INTENT_PHRASE, ENTITY, LOCATION)
- `crawl_runs` - Crawler execution history
- `keyword_stats` - Keyword performance analytics
- `post_keyword_matches` - Matched keywords per post
- `drop_reasons` - Reasons for discarded posts

## Frontend Features

### 1. Dashboard
- View all posts with filters (All, Pending, In Progress)
- **"🔍 Run Crawler" button** - Opens modal to trigger crawler
- **Matched keywords display** - Shows keywords on each post card

### 2. Crawler Modal
- Time selection options:
  - Hours (1-168)
  - Days (1-7)
  - Custom date/time picker
- Background execution
- Auto-refresh after 5 seconds

### 3. Post Cards
- Display matched keywords as colored badges
- Show match summary (e.g., "rent + apartment + Sacramento")
- Categories: ACTION, INTENT_PHRASE, ENTITY, LOCATION

## Keyword Filtering System

### Matching Rules
- **STRICT**: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)
- **SOFT**: (≥1 ACTION OR ≥1 INTENT_PHRASE) AND (≥1 LOCATION) AND (weak entity)

### Post Statuses
- `pending_strict` - Full match, shown to frontend
- `pending_soft` - Weak entity match, review queue
- `fetched` - Default status
- `pending` - Standard pending
- `in_progress` - Assigned to worker
- `replied` - Reply posted
- `archived` - Archived

## Running the System

### Start Server
```bash
cd core
python manage.py runserver 0.0.0.0:8000
```

### Access Points
- **Frontend**: http://localhost:8000
- **API Root**: http://localhost:8000/api
- **Health Check**: http://localhost:8000/health
- **Admin Panel**: http://localhost:8000/admin

### Manual Crawler
```bash
python scripts/run_crawler_2days.py
```

## Dependencies

- Django 4.2.2
- Django REST Framework
- SQLAlchemy (for database models)
- APScheduler (for background tasks)
- PRAW (Reddit API)

## Configuration

- Database: SQLite (`reddit_crawler.db`)
- Static files: `static/` directory
- Debug mode: Enabled by default
- Allowed hosts: localhost, 127.0.0.1

## Notes

- All keyword filtering uses SQLite-compatible queries
- Frontend is a Single Page Application (SPA)
- API uses Django REST Framework
- Background tasks run in separate threads
- Database migrations handled via Alembic (SQLAlchemy) and Django migrations

