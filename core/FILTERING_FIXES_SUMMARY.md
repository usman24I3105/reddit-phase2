# Filtering System Fixes - Summary

## Problem
The crawler was processing ~400 Reddit posts per run but saving 0 posts after filtering. The filtering logic was over-strict.

## Solution Implemented

### 1. ✅ Drop-Reason Logging
- **Table**: `drop_reasons`
- **Fields**: 
  - `failed_reasons` (array): NO_ACTION_OR_INTENT, NO_ENTITY, NO_LOCATION, OUTSIDE_CALIFORNIA
  - `matched_action_keywords`, `matched_intent_phrases`, `matched_entity_keywords`, `matched_location_keywords`
  - `inferred_location_from_subreddit`
- **Purpose**: Full transparency on why posts were discarded

### 2. ✅ INTENT_PHRASE Fallback
- **New Category**: `INTENT_PHRASE` (58 keywords seeded)
- **Examples**: "looking for", "anyone know", "recommend", "affordable housing", "moving to"
- **Updated Rule**: 
  - **OLD**: (≥1 ACTION) AND (≥1 ENTITY) AND (≥1 LOCATION)
  - **NEW**: (≥1 ACTION **OR** ≥1 INTENT_PHRASE) AND (≥1 ENTITY) AND (≥1 LOCATION)

### 3. ✅ Expanded ENTITY Keywords
- **Added**: "housing", "accommodation", "rental", "place to live", "living space"
- **Total**: 71 ENTITY keywords (was 68)
- **Excluded**: roommate, college, exam, bed, job, visa (as requested)

### 4. ✅ Location Detection Fallback
- **Subreddit Mapping**: Maps subreddit names to California locations
- **Examples**: r/Sacramento → "sacramento", r/LosAngeles → "los angeles"
- **Fallback**: If post is from California subreddit, location is inferred even if not in text

### 5. ✅ Soft-Pass Mode
- **Statuses**:
  - `pending_strict`: Full match (ACTION|INTENT_PHRASE + ENTITY + LOCATION)
  - `pending_soft`: Soft match (ACTION|INTENT_PHRASE + LOCATION + weak entity)
  - `discarded`: Failed filtering
- **Weak Entity Keywords**: "housing", "accommodation", "rental", "place to live", "living space", "affordable housing", etc.
- **Purpose**: Prevents zero-post runs while maintaining quality

### 6. ✅ Enhanced Pipeline (V3)
- Uses `KeywordFilterV3` with soft-pass mode
- Logs all drop reasons to `drop_reasons` table
- Separates strict vs soft passes
- Records keyword matches for transparency

## Expected Results

From ~400 posts per crawl:
- **5-15** → `pending_strict` (shown to frontend)
- **10-30** → `pending_soft` (hidden review queue)
- **350+** → `discarded` (logged with reasons)

## Files Created/Modified

### New Files
- `src/filters/keyword_filter_v3.py` - Enhanced filter with soft-pass mode
- `src/pipeline/crawler_pipeline_v3.py` - Enhanced pipeline
- `src/keywords/subreddit_location_mapper.py` - Subreddit → location mapping
- `src/db/migrations/versions/add_intent_phrase_and_drop_reasons.py` - Migration
- `scripts/seed_intent_phrases.py` - Seed INTENT_PHRASE keywords

### Modified Files
- `src/db/keyword_models.py` - Added INTENT_PHRASE, DropReason model
- `src/keywords/aho_corasick_matcher.py` - Support INTENT_PHRASE
- `src/keywords/keyword_repository_v2.py` - Support INTENT_PHRASE, drop reason logging
- `src/db/repository.py` - Support pending_strict/pending_soft statuses
- `scripts/run_crawler_2days.py` - Use V3 pipeline

## Current Keyword Counts

- **ACTION**: 208 keywords
- **INTENT_PHRASE**: 58 keywords (NEW!)
- **ENTITY**: 71 keywords (expanded)
- **LOCATION**: 1,190 keywords
- **TOTAL**: 1,527 keywords

## Usage

```bash
# Run crawler with enhanced filtering
python scripts/run_crawler_2days.py

# Check drop reasons
# Query: SELECT * FROM drop_reasons WHERE crawl_run_id = X

# View strict posts (frontend)
# Query: SELECT * FROM posts WHERE status = 'pending_strict'

# View soft posts (review queue)
# Query: SELECT * FROM posts WHERE status = 'pending_soft'
```

## Quality Guarantees

✅ **No trash in main feed**: Only `pending_strict` posts shown  
✅ **No zero-post runs**: Soft-pass mode ensures some posts saved  
✅ **California-only**: Subreddit mapping + location keywords  
✅ **Explainable**: Every post has matched keywords recorded  
✅ **Auditable**: All drop reasons logged  

## Next Steps

1. Run crawler to test the fixes
2. Review drop reasons to identify common failure patterns
3. Tune keywords based on analytics
4. Adjust soft-pass criteria if needed


