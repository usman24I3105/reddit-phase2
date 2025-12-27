# Frontend Features - Crawler & Keyword Display

## Summary

I've added two major features to the frontend:

### 1. **Crawler Trigger Button with Time Selection**

**Location:** Dashboard header (next to filter buttons)

**Features:**
- Button: "🔍 Run Crawler"
- Modal with time selection options:
  - **Hours**: Select number of hours (1-168)
  - **Days**: Select number of days (1-7)
  - **Custom**: Select custom start date/time
- Background execution (non-blocking)
- Auto-refresh posts after 5 seconds

**API Endpoint:** `POST /api/crawler/trigger`
```json
{
  "hours_back": 6,  // Optional
  "days_back": 1,   // Optional
  "custom_start": "2024-12-27T10:00:00Z"  // Optional
}
```

### 2. **Matched Keywords Display on Posts**

**Location:** Each post card (below post body, above engagement metrics)

**Features:**
- Shows all matched keywords in colored badges:
  - ACTION keywords
  - INTENT_PHRASE keywords
  - ENTITY keywords
  - LOCATION keywords
- Displays match summary (e.g., "rent + apartment + Sacramento")
- Automatically loads keywords for each post
- Gracefully handles posts without keyword data

**API Endpoint:** `GET /api/analytics/posts/{post_id}/keywords`

**Response:**
```json
{
  "post_id": 720,
  "reddit_post_id": "abc123",
  "matched_action_keywords": ["rent", "buy"],
  "matched_intent_phrases": ["looking for"],
  "matched_entity_keywords": ["apartment", "house"],
  "matched_location_keywords": ["Sacramento", "CA"],
  "match_summary": "rent + apartment + Sacramento",
  "matched_at": "2024-12-27T22:19:32Z"
}
```

## Where Filtered Posts Are Saved

**Database Table:** `posts`

**Status Values:**
- `pending_strict`: Posts that matched all criteria (ACTION/INTENT + ENTITY + LOCATION)
- `pending_soft`: Posts with weak entity match (for review queue)
- `fetched`: Default status for new posts
- `pending`: Standard pending status
- `in_progress`: Assigned to a worker
- `replied`: Reply posted
- `archived`: Archived

**Query Posts:**
```sql
SELECT * FROM posts WHERE status IN ('pending_strict', 'pending_soft') ORDER BY fetched_at DESC;
```

**Via API:**
```javascript
// Get all posts
const posts = await api.getPosts();

// Get only strict matches
const strict = await api.getPosts('pending_strict');

// Get only soft matches
const soft = await api.getPosts('pending_soft');
```

## Database Schema

### Posts Table
- `id`: Primary key
- `reddit_post_id`: Unique Reddit post ID
- `subreddit`: Subreddit name
- `title`: Post title
- `body`: Post body/selftext
- `status`: Post status (pending_strict, pending_soft, etc.)
- `created_at`: When record was created
- `fetched_at`: When post was fetched from Reddit
- `created_utc`: Original Reddit post creation time

### Post Keyword Matches Table
- `post_id`: Foreign key to posts.id
- `matched_action_keywords`: JSON array
- `matched_intent_phrases`: JSON array (NEW)
- `matched_entity_keywords`: JSON array
- `matched_location_keywords`: JSON array
- `match_summary`: Human-readable summary

## Testing

1. **Test Crawler Trigger:**
   - Go to dashboard
   - Click "🔍 Run Crawler"
   - Select time period (e.g., 6 hours)
   - Click "Start Crawler"
   - Wait 5 seconds, posts should refresh

2. **Test Keyword Display:**
   - View any post on dashboard
   - Keywords should appear below post body
   - Click on post to see full details

## Files Modified

1. **Backend:**
   - `src/api/crawler_routes.py` - New crawler API endpoint
   - `src/api/keyword_routes.py` - Updated PostMatchResponse to include matched_intent_phrases
   - `main.py` - Added crawler router

2. **Frontend:**
   - `static/js/api.js` - Added crawler and keyword API methods
   - `static/js/app.js` - Added crawler modal and trigger button
   - `static/js/components.js` - Added keyword display to post cards

3. **Database:**
   - Added `matched_intent_phrases` column to `post_keyword_matches` table

## Next Steps

1. Test the crawler with different time periods
2. Verify keywords display correctly on all posts
3. Check that `pending_strict` and `pending_soft` posts are visible
4. Monitor crawler status via `GET /api/crawler/status`

