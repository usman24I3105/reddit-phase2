# High-Precision Keyword Filtering System

## Overview

This system implements a **deterministic, explainable, auditable, and scalable** keyword filtering engine for California real estate leads from Reddit.

### Core Principle
**Quality over quantity**: 20 perfect posts > 7000 noisy posts.

### Matching Rule
A post is accepted **ONLY IF** it contains:
- **≥1 ACTION keyword** (intent words: buy, sell, rent, relocating, etc.)
- **AND ≥1 ENTITY keyword** (real estate objects: house, apartment, condo, etc.)
- **AND ≥1 LOCATION keyword** (California places: cities, counties, neighborhoods)

If **ANY** condition fails → post is **immediately discarded**.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    CRAWLER PIPELINE V2                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. FETCH         → Reddit API (all configured subreddits)      │
│       ↓                                                         │
│  2. AD FILTER     → Remove advertisements/spam                  │
│       ↓                                                         │
│  3. KEYWORD       → HIGH-PRECISION FILTER                       │
│     FILTER          (ACTION ∩ ENTITY ∩ LOCATION)               │
│       ↓                                                         │
│  4. DEDUPLICATE   → Skip already-seen posts                     │
│       ↓                                                         │
│  5. PERSIST       → Save to database                            │
│       ↓                                                         │
│  6. RECORD        → Store matched keywords (transparency)       │
│     MATCHES                                                     │
│       ↓                                                         │
│  7. ANALYTICS     → Update keyword performance stats            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Keyword Categories

### 1. ACTION Keywords (Intent)
Words that indicate **user intent** for real estate transactions.

Examples:
- `moving to`, `relocating to`, `planning to move`
- `buy a house`, `buying a house`, `looking to buy`
- `rent vs buy`, `should i rent or buy`
- `first time home buyer`, `preapproval`, `mortgage`
- `best neighborhoods`, `where should i live`

### 2. ENTITY Keywords (Objects)
Words that reference **real estate objects**.

Examples:
- `house`, `home`, `apartment`, `condo`, `townhouse`
- `property`, `unit`, `studio`, `duplex`
- `real estate`, `housing`, `new construction`
- `bedroom`, `bathroom`, `garage`, `backyard`

### 3. LOCATION Keywords (California)
**California-specific** places only.

Examples:
- Major cities: `los angeles`, `san francisco`, `san diego`, `sacramento`
- Counties: `orange county`, `alameda county`, `san bernardino county`
- Regions: `bay area`, `socal`, `silicon valley`, `inland empire`
- Neighborhoods: `hollywood`, `dtla`, `mission district`

---

## Database Schema

### `keywords_v2` Table
```sql
CREATE TABLE keywords_v2 (
    id              INTEGER PRIMARY KEY,
    keyword         VARCHAR(200) NOT NULL,      -- Original keyword
    normalized_keyword VARCHAR(200) NOT NULL,   -- Lowercase, no punctuation
    category        ENUM('ACTION', 'ENTITY', 'LOCATION'),
    active          BOOLEAN DEFAULT TRUE,
    priority        INTEGER DEFAULT 1,          -- Reserved for future
    client_id       VARCHAR(100) DEFAULT 'default',
    created_at      TIMESTAMP,
    updated_at      TIMESTAMP
);
```

### `crawl_runs` Table
```sql
CREATE TABLE crawl_runs (
    id              INTEGER PRIMARY KEY,
    started_at      TIMESTAMP,
    completed_at    TIMESTAMP,
    total_fetched   INTEGER,
    total_matched   INTEGER,
    total_saved     INTEGER,
    duplicates_skipped INTEGER,
    status          VARCHAR(20),    -- running, completed, failed
    error_message   TEXT
);
```

### `keyword_stats` Table
```sql
CREATE TABLE keyword_stats (
    id              INTEGER PRIMARY KEY,
    keyword_id      INTEGER REFERENCES keywords_v2(id),
    crawl_run_id    INTEGER REFERENCES crawl_runs(id),
    matched_count   INTEGER,        -- Posts this keyword matched
    filtered_count  INTEGER         -- Posts kept after full filter
);
```

### `post_keyword_matches` Table
```sql
CREATE TABLE post_keyword_matches (
    id              INTEGER PRIMARY KEY,
    post_id         INTEGER REFERENCES posts(id),
    crawl_run_id    INTEGER REFERENCES crawl_runs(id),
    reddit_post_id  VARCHAR(50),
    matched_action_keywords  JSON,   -- ["buy", "looking to buy"]
    matched_entity_keywords  JSON,   -- ["house", "home"]
    matched_location_keywords JSON,  -- ["sacramento"]
    match_summary   VARCHAR(500)     -- "buy + house + sacramento"
);
```

---

## API Endpoints

### Keywords Management

```http
# List all keywords
GET /keywords?category=ACTION&active_only=true

# Get keyword counts
GET /keywords/counts

# Create keyword
POST /keywords
{
    "keyword": "looking to buy",
    "category": "ACTION",
    "active": true
}

# Update keyword
PATCH /keywords/{id}
{
    "active": false
}

# Delete keyword
DELETE /keywords/{id}

# Seed default keywords
POST /keywords/seed
```

### Analytics

```http
# Get keyword performance analytics
GET /analytics/keywords

# Example response:
{
    "rent": {"category": "ACTION", "matched": 120, "kept": 9},
    "sacramento": {"category": "LOCATION", "matched": 80, "kept": 12}
}

# Get crawl run history
GET /analytics/crawl-runs

# Get keyword stats for specific crawl run
GET /analytics/crawl-runs/{run_id}/keywords

# Get matched keywords for a post
GET /analytics/posts/{post_id}/keywords

# Example response:
{
    "post_id": 123,
    "reddit_post_id": "abc123",
    "matched_action_keywords": ["moving to", "relocating"],
    "matched_entity_keywords": ["house", "home"],
    "matched_location_keywords": ["sacramento"],
    "match_summary": "moving to + house + sacramento"
}
```

---

## Performance Optimization

### 1. Aho-Corasick Automaton
- O(n + m + z) time complexity
- n = text length, m = total patterns length, z = matches found
- Efficient for thousands to millions of keywords

### 2. Category-wise Short-Circuit
```
1. Check ACTION keywords first
   → If NO match → REJECT immediately (skip ENTITY & LOCATION)

2. Check ENTITY keywords
   → If NO match → REJECT immediately (skip LOCATION)

3. Check LOCATION keywords
   → If NO match → REJECT

4. ALL THREE matched → ACCEPT
```

### 3. Text Normalization
Before matching:
- Lowercase
- Remove punctuation (keep hyphens for "first-time")
- Collapse whitespace
- Simple lemmatization (optional)

---

## Usage

### Initialize the System
```bash
cd core
python scripts/init_keyword_system.py --places-file ../keywords/places_california_complete_v2.txt
```

### Manual Crawl with Filtering
```http
POST /admin/run-crawler
```

### Check Results
```http
# Get keyword analytics
GET /analytics/keywords

# See why a post was kept
GET /analytics/posts/123/keywords
```

---

## Configuration

### Environment Variables
```bash
# Enable V2 pipeline (default: true)
USE_V2_PIPELINE=true

# Crawler interval
CRAWLER_INTERVAL_HOURS=12

# Database
DATABASE_URL=sqlite:///./reddit_crawler.db
```

---

## Transparency & Auditability

Every accepted post stores:
- `matched_action_keywords` - Which ACTION keywords matched
- `matched_entity_keywords` - Which ENTITY keywords matched
- `matched_location_keywords` - Which LOCATION keywords matched
- `match_summary` - Human-readable summary (e.g., "rent + apartment + Sacramento")

This allows:
1. **Explaining decisions** to clients ("This post was kept because...")
2. **Identifying bad keywords** (high match, low keep → keyword is too broad)
3. **Adding better synonyms** (low match → need more variants)

---

## Future-Proofing (Not Implemented Yet)

The code structure supports:
- **Keyword priority weights** - Some keywords more important
- **Phrase-level keywords** - "first time home buyer" as single unit
- **Per-client keyword isolation** - Different keywords per client
- **Embedding-based matching** - Optional ML layer on top

---

## Summary

| Feature | Implementation |
|---------|----------------|
| Deterministic | ✅ No ML, no guessing |
| Explainable | ✅ Stores matched keywords |
| Auditable | ✅ Full analytics per crawl |
| Scalable | ✅ Aho-Corasick + indexes |
| California-only | ✅ Location category |
| High precision | ✅ 3-way AND filter |

**Final Rule**: If a post does not clearly show BUY/SELL/RENT/MOVE intent in California, it **never reaches the frontend**.


