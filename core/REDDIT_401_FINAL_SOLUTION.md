# Reddit 401 Error - Final Solution

## Diagnosis

The direct API test confirms that **Reddit is rejecting your CLIENT_ID or CLIENT_SECRET** at the OAuth authentication level. This means:

- ✅ BOM issue: **FIXED**
- ✅ USER_AGENT format: **UPDATED** (now includes version)
- ✅ Code improvements: **COMPLETED** (retry logic, better error handling)
- ❌ **Credentials are invalid**: Reddit API is rejecting them

## Root Cause

Even though the credentials worked before, Reddit is now returning `401 Unauthorized` when trying to get an OAuth token. This typically happens when:

1. **CLIENT_SECRET was regenerated** - Reddit apps allow secret regeneration
2. **App was deleted and recreated** - New app = new credentials
3. **Credentials were copied incorrectly** - Extra spaces, wrong values
4. **Reddit revoked the app** - Due to policy violations or inactivity

## Solution

### Step 1: Verify Your Reddit App

1. Go to: **https://www.reddit.com/prefs/apps**
2. Log in with your Reddit account (`Zealousideal_Ant7379`)
3. Look for your app named **"Crown Coastal"**

### Step 2: Check Current Credentials

**In your .env file:**
- CLIENT_ID: `Ai_fwxtYuWOOZINpUfnjhQ`
- CLIENT_SECRET: `0Atr5eaE2kyLFyZUIwilCUDCm8DbKw`

**In Reddit:**
- CLIENT_ID: Should be the string **under** the app name
- CLIENT_SECRET: Click **"edit"** on your app to see the secret

### Step 3: Update Credentials

**If credentials don't match:**

1. Copy the **exact** CLIENT_ID from Reddit (under app name)
2. Copy the **exact** CLIENT_SECRET from Reddit (click edit to see it)
3. Update your `.env` file:
   ```env
   REDDIT_CLIENT_ID=your_new_client_id_here
   REDDIT_CLIENT_SECRET=your_new_client_secret_here
   REDDIT_USER_AGENT=Crown Coastal/1.0 by /u/Zealousideal_Ant7379
   ```
4. **Important**: No spaces, no quotes, exact match

**If app doesn't exist:**

1. Click **"create another app..."** or **"create app"**
2. Fill in:
   - **Name**: `Crown Coastal`
   - **Type**: `script`
   - **Description**: (optional)
   - **Redirect URI**: `http://localhost:8080`
3. Click **"create app"**
4. Copy the new CLIENT_ID and CLIENT_SECRET
5. Update your `.env` file

### Step 4: Test

After updating credentials:

```bash
python scripts/direct_reddit_api_test.py
```

This will test if the credentials work directly with Reddit API.

### Step 5: Restart Application

After fixing credentials:
1. Save `.env` file
2. Restart your Django/FastAPI server
3. Try running the crawler again

## What Was Fixed

1. ✅ **BOM Character**: Removed from `.env` file
2. ✅ **USER_AGENT Format**: Updated to include version (`Crown Coastal/1.0 by /u/Zealousideal_Ant7379`)
3. ✅ **Retry Logic**: Added automatic retry with fresh clients on 401 errors
4. ✅ **Error Handling**: Improved error messages and diagnostics
5. ✅ **Token Caching**: Disabled session reuse to avoid cached token issues

## Files Modified

- `core/.env` - BOM removed, USER_AGENT updated
- `core/src/reddit/auth.py` - Improved authentication with retry logic
- `core/src/reddit/fetcher.py` - Added retry mechanism for 401 errors
- `core/scripts/direct_reddit_api_test.py` - Direct API test (bypasses PRAW)
- `core/scripts/test_reddit_with_retry.py` - Test with fresh clients

## Next Steps

1. **Verify credentials** at https://www.reddit.com/prefs/apps
2. **Update .env** if credentials don't match
3. **Test** with `python scripts/direct_reddit_api_test.py`
4. **Restart** your application
5. **Run crawler** again

The code is now ready and will handle transient 401 errors with retry logic. Once you update the credentials to match what's in Reddit, everything should work.

