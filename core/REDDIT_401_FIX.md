# Reddit API 401 Error - Solution Guide

## Problem
All Reddit API requests are failing with `401 HTTP response` (Unauthorized) errors.

## Root Cause
The Reddit API is rejecting the authentication credentials. This can happen when:
1. **CLIENT_ID is incorrect** - The client ID doesn't match your Reddit app
2. **CLIENT_SECRET is incorrect** - The secret key is wrong or has been regenerated
3. **USER_AGENT is missing or invalid** - Must be in format: `"AppName/Version by /u/YourUsername"`
4. **Reddit app was deleted or revoked** - The app credentials are no longer valid
5. **BOM character in .env file** - Byte Order Mark can corrupt credential values (FIXED)

## What Was Fixed

### 1. BOM Character Issue
- ✅ Fixed BOM (Byte Order Mark) in `.env` file that could corrupt credential values
- Run: `python scripts/fix_env_bom.py` if you see BOM warnings

### 2. Improved Error Handling
- ✅ Added specific 401 error detection and handling
- ✅ Better error messages pointing to credential verification
- ✅ Diagnostic script to check credentials

## Solution Steps

### Step 1: Verify Your Reddit App Credentials

1. Go to https://www.reddit.com/prefs/apps
2. Log in with your Reddit account
3. Find your app (or create a new one if it was deleted)
4. Check the credentials:
   - **Client ID**: The string under your app name (looks like: `Ai_fwxtYuW...`)
   - **Client Secret**: The "secret" field (looks like: `0Atr5eaE2k...`)
   - **User Agent**: Should be in format: `"AppName/Version by /u/YourUsername"`

### Step 2: Update Your .env File

Make sure your `.env` file contains the correct credentials:

```env
REDDIT_CLIENT_ID=your_actual_client_id_here
REDDIT_CLIENT_SECRET=your_actual_client_secret_here
REDDIT_USER_AGENT=YourAppName/1.0 by /u/YourRedditUsername
```

**Important Notes:**
- Remove any quotes around the values
- No spaces before or after the `=` sign
- USER_AGENT must include `by /u/YourUsername` format
- Make sure there's no BOM character (run `fix_env_bom.py` if unsure)

### Step 3: Test Your Credentials

Run the diagnostic script:

```bash
python scripts/diagnose_reddit_401.py
```

This will:
- Check if `.env` file exists and has no BOM
- Verify credentials are loaded
- Test Reddit API connection
- Provide specific error messages

### Step 4: Create a New Reddit App (If Needed)

If your app was deleted or you can't find it:

1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app..." or "create app"
3. Fill in:
   - **Name**: Your app name (e.g., "Crown Coastal")
   - **Type**: Select "script"
   - **Description**: Optional
   - **About URL**: Optional
   - **Redirect URI**: `http://localhost:8080` (required but not used for script apps)
4. Click "create app"
5. Copy the new CLIENT_ID and CLIENT_SECRET
6. Update your `.env` file

### Step 5: Restart Your Application

After updating credentials:
1. Save the `.env` file
2. Restart your Django/FastAPI server
3. Try running the crawler again

## Common Issues

### Issue: "Credentials are loaded but still getting 401"
**Solution**: The credentials might be incorrect. Double-check:
- CLIENT_ID matches exactly (no extra spaces, correct case)
- CLIENT_SECRET matches exactly
- USER_AGENT is in correct format: `"AppName/Version by /u/Username"`

### Issue: "Reddit app not found"
**Solution**: The app might have been deleted. Create a new one at https://www.reddit.com/prefs/apps

### Issue: "BOM character detected"
**Solution**: Run `python scripts/fix_env_bom.py` to fix it

### Issue: "Credentials work locally but not on PythonAnywhere"
**Solution**: 
1. Make sure `.env` file is uploaded to PythonAnywhere
2. Or set environment variables in PythonAnywhere web app settings
3. Restart the web app after updating

## Verification

After fixing, you should see:
- ✅ No 401 errors in logs
- ✅ Successful post fetching from subreddits
- ✅ Diagnostic script shows "Connection: [OK]"

## Files Modified

- `core/src/reddit/fetcher.py` - Added 401 error handling
- `core/src/reddit/auth.py` - Added 401 error detection
- `core/scripts/diagnose_reddit_401.py` - Diagnostic script
- `core/scripts/fix_env_bom.py` - BOM fix script (already existed)

## Next Steps

1. Verify your Reddit app credentials at https://www.reddit.com/prefs/apps
2. Update `.env` file with correct credentials
3. Run diagnostic script to verify
4. Restart application
5. Test crawler again

If issues persist, check the diagnostic script output for specific error messages.

