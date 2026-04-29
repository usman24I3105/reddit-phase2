# PythonAnywhere Deployment Checklist

## Static Files That Need to Be Uploaded

The following static files have been modified and **MUST be uploaded** to PythonAnywhere for the worker panel changes to work:

### 1. JavaScript Files (CRITICAL - Worker Panel Changes)
Upload these files to: `/home/YOUR_USERNAME/core/static/js/`

- ✅ **app.js** - Contains all worker panel changes:
  - AI reply generation functionality
  - Removed "In Progress" and "Run Crawler" buttons
  - Updated post classification logic
  - AI reply caching
  - Comment loading fixes

- ✅ **components.js** - Updated keyword display:
  - Pill-style keyword tags
  - Color-coded keyword categories
  - Status badges (DM, Comment, Skip)

- ✅ **api.js** - Added AI reply generation endpoint

### 2. HTML Files
Upload to: `/home/YOUR_USERNAME/core/static/`

- ✅ **index.html** - Updated version numbers from `v=4` to `v=5`

### 3. CSS Files
Upload to: `/home/YOUR_USERNAME/core/static/`

- ✅ **styles.css** - Added styles for:
  - Keyword pill-style tags (ACTION, INTENT, ENTITY, LOCATION)
  - New status badges (badge-dm, badge-comment, badge-skip)

### 4. Admin Panel Files (If Admin Panel is Used)
Upload to: `/home/YOUR_USERNAME/core/static/`

- ✅ **admin-panel.html** - AI Prompts tab added
- ✅ **admin-panel.js** - AI prompt management functionality

## How to Upload Files to PythonAnywhere

### Method 1: Using PythonAnywhere Files Tab (Recommended)
1. Log into PythonAnywhere dashboard
2. Go to **Files** tab
3. Navigate to `/home/YOUR_USERNAME/core/static/js/`
4. Upload the modified files:
   - `app.js`
   - `components.js`
   - `api.js`
5. Navigate to `/home/YOUR_USERNAME/core/static/`
6. Upload:
   - `index.html`
   - `styles.css`
   - `admin-panel.html` (if using admin panel)
   - `admin-panel.js` (if using admin panel)

### Method 2: Using Git (If Using Version Control)
```bash
# On PythonAnywhere console
cd /home/YOUR_USERNAME/core
git pull origin main  # or your branch name
```

### Method 3: Using SCP/SFTP
```bash
# From your local machine
scp core/static/js/app.js YOUR_USERNAME@ssh.pythonanywhere.com:/home/YOUR_USERNAME/core/static/js/
scp core/static/js/components.js YOUR_USERNAME@ssh.pythonanywhere.com:/home/YOUR_USERNAME/core/static/js/
scp core/static/js/api.js YOUR_USERNAME@ssh.pythonanywhere.com:/home/YOUR_USERNAME/core/static/js/
scp core/static/index.html YOUR_USERNAME@ssh.pythonanywhere.com:/home/YOUR_USERNAME/core/static/
scp core/static/styles.css YOUR_USERNAME@ssh.pythonanywhere.com:/home/YOUR_USERNAME/core/static/
```

## After Uploading Files

1. **Reload Web App**: Go to PythonAnywhere **Web** tab and click "Reload"

2. **Clear Browser Cache**: 
   - Hard refresh: `Ctrl+Shift+R` (Windows) or `Cmd+Shift+R` (Mac)
   - Or use incognito/private window

3. **Verify Files Are Updated**:
   - Open browser DevTools (F12)
   - Go to Network tab
   - Reload page
   - Check that `app.js?v=5` is loaded (not cached)
   - Check file timestamps in Network tab

## Static Files Mapping (If Using Django Static Files)

If you're using Django's static files system, ensure in PythonAnywhere **Web** tab:

- **Static files mapping**:
  - URL: `/static/`
  - Directory: `/home/YOUR_USERNAME/core/static/`

## Verification Checklist

After deployment, verify:

- [ ] `app.js` version shows `v=5` in browser Network tab
- [ ] Worker panel shows AI reply generation button
- [ ] "In Progress" and "Run Crawler" buttons are removed
- [ ] Keywords display as pill-style tags
- [ ] Status badges (DM, Comment, Skip) are visible
- [ ] AI reply generation works when clicking classification buttons
- [ ] Comments load when clicking "Reload Comments"

## Troubleshooting

If changes still don't appear:

1. **Check file paths**: Ensure files are in correct directory
2. **Check file permissions**: Files should be readable (chmod 644)
3. **Check version numbers**: Verify `index.html` has `v=5`
4. **Clear all caches**: Browser cache, CDN cache (if any)
5. **Check server logs**: Look for 404 errors for static files
6. **Verify static files mapping**: Check PythonAnywhere Web tab configuration




