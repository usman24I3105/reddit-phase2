# 🧪 Testing Guide - Reddit Crawler System

## Prerequisites

1. Backend running on port 8000
2. Frontend accessible at http://localhost:8000
3. Reddit API credentials configured in `.env`
4. Database initialized

## ✅ Test 1: Fix 404 Errors

### Keyword Endpoint (Previously 404)
**Before:** GET `/api/analytics/posts/157/keywords` → 404 Not Found
**After:** Should return empty data:
```json
{
  "post_id": 157,
  "reddit_post_id": null,
  "matched_action_keywords": [],
  "matched_intent_phrases": [],
  "matched_entity_keywords": [],
  "matched_location_keywords": [],
  "match_summary": null,
  "matched_at": null
}
```

**Test Steps:**
1. Open browser console
2. Check Network tab
3. Load dashboard
4. Verify no 404 errors for keyword endpoints
5. All should return 200 OK (even if empty)

## ✅ Test 2: Run Crawler Functionality

### Test the Modal
1. Click "🔍 Run Crawler" button
2. Modal should appear with 4 options:
   - Last 6 hours
   - Last 12 hours (highlighted as recommended)
   - Last 24 hours
   - Custom time range

### Test Time Selection
1. Select "Last 6 hours"
2. Click "Start Crawler"
3. Modal should close
4. Notification overlay should appear with spinner

### Test Execution Flow
1. Notification shows:
   - "🔍 Crawler Running..."
   - "Fetching posts from the last 6 hours"
   - Run ID (UUID)
   - Started time

2. Button changes:
   - From: "🔍 Run Crawler"
   - To: "⏳ Crawling..." (disabled)

3. After completion (polling every 3s):
   - Notification updates to "✓ Crawl Completed"
   - Shows summary:
     - Fetched: X
     - Saved: Y
     - Discarded: X-Y
     - Time window: 6h
   - Button re-enabled
   - Posts auto-refresh

### Test Custom Time Range
1. Click "🔍 Run Crawler"
2. Select "Custom time range"
3. Input field appears
4. Enter "48" (for 48 hours)
5. Click "Start Crawler"
6. Should crawl last 48 hours

## ✅ Test 3: Runtime Filter

### Test Apply Filter
1. Click "🎯 Apply Filter" button
2. Modal should appear with textarea
3. Enter keywords:
   ```
   rent
   moving
   sacramento
   apartment
   ```
4. Click "Apply Filter"
5. Modal closes
6. Success notification: "Filter applied: X/Y posts match"
7. Only matching posts visible

### Test Clear Filter
1. Click "🎯 Apply Filter"
2. Click "Clear Filter"
3. Success notification: "Filter cleared"
4. All posts visible again

### Verify No Re-crawl
1. Apply filter with keywords
2. Check Network tab in browser
3. Verify NO calls to `/api/crawler/run` or `/api/crawler/trigger`
4. Only calls to `/api/posts/apply-filter`

## ✅ Test 4: Keyword Display

### Check Post Cards
1. Load dashboard with posts
2. Each post card should show (if keyword data exists):
   - "Matched Keywords:" label
   - Colored badges for each keyword
   - Categories: ACTION, INTENT_PHRASE, ENTITY, LOCATION
   - Match summary

### Test Graceful Handling
1. Posts without keyword data should:
   - NOT show 404 errors
   - Display normally without keyword section
   - No console errors

## ✅ Test 5: API Endpoints

### Test POST /api/crawler/run
```bash
curl -X POST http://localhost:8000/api/crawler/run \
  -H "Content-Type: application/json" \
  -d '{"time_window_hours": 12}'
```

**Expected Response:**
```json
{
  "status": "started",
  "crawl_run_id": "uuid-here",
  "started_at": "2025-12-27T23:00:00Z",
  "time_window_hours": 12,
  "message": "Crawler started (fetching last 12 hours)"
}
```

### Test POST /api/posts/apply-filter
```bash
curl -X POST http://localhost:8000/api/posts/apply-filter \
  -H "Content-Type: application/json" \
  -d '{"keywords": ["rent", "sacramento"]}'
```

**Expected Response:**
```json
{
  "filtered_post_ids": [123, 456, 789],
  "total_filtered": 3,
  "total_posts": 150,
  "keywords_used": ["rent", "sacramento"]
}
```

### Test GET /api/crawler/status
```bash
curl http://localhost:8000/api/crawler/status
```

**Expected Response:**
```json
{
  "status": "completed",
  "crawl_run_id": "uuid-here",
  "started_at": "2025-12-27T23:00:00Z",
  "completed_at": "2025-12-27T23:05:00Z",
  "posts_fetched": 412,
  "posts_matched": 11,
  "posts_saved": 11
}
```

## ✅ Test 6: Error Handling

### Test Invalid Time Window
1. Click "🔍 Run Crawler"
2. Select "Custom"
3. Enter "0" or "-5"
4. Click "Start Crawler"
5. Should show error: "Please enter a valid number of hours"

### Test Empty Filter
1. Click "🎯 Apply Filter"
2. Leave textarea empty
3. Click "Apply Filter"
4. Should show error: "Please enter at least one keyword"

### Test Network Errors
1. Stop backend
2. Try to run crawler
3. Should show error message
4. Frontend should not crash

## 🎯 Success Criteria

**All tests should pass:**
- ✅ No 404 errors in console
- ✅ Crawler runs successfully
- ✅ Time selection works (6h, 12h, 24h, custom)
- ✅ Execution state shows (spinner → summary)
- ✅ Runtime filter works without re-crawl
- ✅ Keyword display works (or gracefully handles empty)
- ✅ All API endpoints return valid responses
- ✅ Error handling works properly
- ✅ UI is professional and clean

## 📊 Expected Database Changes

### After Running Crawler:
- New entry in `crawl_runs` table with:
  - `id` (UUID)
  - `started_at` (timestamp)
  - `completed_at` (timestamp)
  - `status` ('completed' or 'failed')
  - `posts_fetched` (count)
  - `posts_saved` (count)

### After Applying Filter:
- **NO** database changes
- Filter is client-side only

## 🔍 Debugging Tips

### Check Backend Logs:
```bash
# Look for:
- "Manual crawler trigger requested"
- "Crawler triggered: run_id=..."
- "Crawler completed: X saved, Y discarded"
- "Runtime filter applied: X/Y posts matched"
```

### Check Browser Console:
```javascript
// Should see:
- "Crawler started" logs
- "Fetching comments from..." logs
- NO 404 errors
- NO undefined errors
```

### Check Network Tab:
```
✅ POST /api/crawler/run → 200 OK
✅ GET /api/crawler/status → 200 OK (polling every 3s)
✅ POST /api/posts/apply-filter → 200 OK
✅ GET /api/analytics/posts/{id}/keywords → 200 OK (not 404)
```

## 🚀 Quick Smoke Test

1. **Start backend**: `python manage.py runserver`
2. **Open browser**: http://localhost:8000
3. **Click Run Crawler**: Select 6 hours → Start
4. **Wait for completion**: ~30 seconds
5. **Click Apply Filter**: Enter "rent, sacramento" → Apply
6. **Verify**: Only matching posts visible
7. **Clear filter**: Click Clear Filter
8. **Verify**: All posts visible again

**If all steps work → System is working correctly!** ✅

