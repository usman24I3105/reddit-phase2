# AI Reply Generation Fix & Updates

## Summary of Changes

This document summarizes the fixes and improvements made to resolve the HTTP 500 error and implement the new AI reply generation flow.

## Issues Fixed

### 1. HTTP 500 Error in AI Reply Generation
**Problem:** The `/api/posts/{post_id}/generate-reply` endpoint was returning HTTP 500 errors.

**Root Causes:**
- Missing or empty OpenAI API key validation
- Insufficient error handling and logging
- Missing comments context in prompt generation

**Fixes Applied:**
- Added comprehensive error handling with specific error types (ValueError, ImportError, etc.)
- Added OpenAI API key validation before attempting to generate replies
- Added comments fetching for better context in AI prompts
- Improved logging with full tracebacks for debugging
- Better error messages returned to the frontend

**Files Modified:**
- `core/src/api/django_views.py` - Enhanced `generate_ai_reply` endpoint

### 2. Updated AI Prompts with "Alex Rivera" Persona
**Change:** Replaced generic real estate agent prompts with the "Alex Rivera" persona prompt as specified.

**New Prompt Characteristics:**
- Warm, empathetic, knowledgeable persona
- 15+ years of experience
- Non-salesy, non-robotic tone
- Focus on adding immediate value
- Human-like conversation style
- No mention of automation/crawlers

**Files Modified:**
- `core/scripts/init_ai_prompts.py` - Updated default prompts
- `core/scripts/update_ai_prompts_alex_rivera.py` - New script to update existing prompts

### 3. Changed Worker Panel Flow
**Previous Behavior:** 
- Clicking "Send DM" or "Send Comment" would auto-generate AI reply immediately
- AI reply was shown in a read-only box

**New Behavior:**
- Clicking "Send DM" or "Send Comment" now:
  1. Classifies the post
  2. Shows a text box where workers can write manually
  3. Provides a "🤖 Generate AI Reply" button to generate AI reply on demand
  4. Workers can edit the AI-generated reply before submitting

**Benefits:**
- Workers have full control over when to use AI
- Can write manually without AI if preferred
- Can edit AI-generated replies before submitting
- More flexible workflow

**Files Modified:**
- `core/static/js/app.js` - Updated classification flow and reply form
- `core/static/index.html` - Updated version numbers (v=6) for cache busting

## Deployment Steps

### Step 1: Update AI Prompts in Database
Run the script to update existing prompts:

```bash
cd core
python scripts/update_ai_prompts_alex_rivera.py
```

Or if you're starting fresh, run:

```bash
python scripts/init_ai_prompts.py
```

### Step 2: Verify OpenAI API Key
Ensure your `.env` file has the OpenAI API key set:

```env
OPENAI_API_KEY=your_api_key_here
```

On PythonAnywhere, make sure this environment variable is set in your web app configuration.

### Step 3: Upload Updated Static Files
Upload the following files to PythonAnywhere:

1. `core/static/index.html` (updated version numbers)
2. `core/static/js/app.js` (new flow implementation)

**Important:** Clear browser cache or do a hard refresh (Ctrl+F5) after uploading.

### Step 4: Restart Web App
Restart your PythonAnywhere web app to load the updated backend code.

### Step 5: Test the Flow
1. Log into the worker panel
2. Click on a post
3. Click "🟢 Send DM" or "🟡 Send Comment"
4. Verify that:
   - A text box appears (not auto-generated AI reply)
   - "🤖 Generate AI Reply" button is visible
   - Clicking the button generates an AI reply
   - You can edit the AI reply before submitting

## Troubleshooting

### If AI Reply Generation Still Fails:

1. **Check OpenAI API Key:**
   ```bash
   # On PythonAnywhere, check your web app environment variables
   # Make sure OPENAI_API_KEY is set correctly
   ```

2. **Check Server Logs:**
   - Look for error messages in PythonAnywhere error logs
   - Check for "OpenAI API key not configured" messages
   - Look for import errors related to OpenAI library

3. **Verify OpenAI Library:**
   ```bash
   pip install openai
   ```

4. **Test API Endpoint Directly:**
   ```bash
   curl -X POST https://your-domain.com/api/posts/{post_id}/generate-reply \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"classification": "send_dm"}'
   ```

### If Frontend Changes Don't Appear:

1. **Clear Browser Cache:**
   - Press Ctrl+F5 (Windows) or Cmd+Shift+R (Mac)
   - Or clear cache manually in browser settings

2. **Verify File Versions:**
   - Check that `index.html` has `?v=6` in script tags
   - Verify `app.js` was uploaded correctly

3. **Check Browser Console:**
   - Open Developer Tools (F12)
   - Look for JavaScript errors
   - Check Network tab for 404 errors on JS files

## Files Changed

### Backend:
- `core/src/api/django_views.py` - Enhanced error handling
- `core/scripts/init_ai_prompts.py` - Updated prompts
- `core/scripts/update_ai_prompts_alex_rivera.py` - New update script

### Frontend:
- `core/static/js/app.js` - New reply flow
- `core/static/index.html` - Version bump (v=6)

## Next Steps

1. Run the prompt update script
2. Upload static files to PythonAnywhere
3. Restart web app
4. Test the new flow
5. Monitor for any errors in logs

If you encounter any issues, check the server logs and browser console for detailed error messages.


