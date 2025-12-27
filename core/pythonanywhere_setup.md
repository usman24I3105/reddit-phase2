# PythonAnywhere Deployment Guide

## Summary of Findings

### Keywords Folder
**Status:** ❌ Not found as a separate folder
- Keywords are managed through the database using `src/keywords/` module
- No external "keywords" folder dependency needed

### Frontend
**Status:** ✅ Found in `core/static/` folder
- Frontend files exist in `core/static/` (HTML, CSS, JS)
- Used by main.py to serve the web interface
- **Frontend IS needed** - it's part of the core application

## Folders Needed for Deployment
```
core/
├── static/              # ✅ NEEDED - Frontend files
├── src/                 # ✅ NEEDED - Core backend logic
├── core/                # ✅ NEEDED - Django settings
├── scripts/             # ✅ NEEDED - Database setup scripts
├── requirements.txt     # ✅ NEEDED
├── main.py             # ✅ NEEDED - FastAPI entry point
├── manage.py           # ✅ NEEDED - Django management
├── wsgi.py             # ✅ NEEDED - PythonAnywhere WSGI
└── .env                # ✅ NEEDED - Environment variables
```

## Step-by-Step Deployment Instructions

### 1. Create PythonAnywhere Account
- Go to https://www.pythonanywhere.com
- Create a free or paid account
- Note your username (needed for paths)

### 2. Upload Your Code
```bash
# Option A: Using Git (Recommended)
cd ~
git clone YOUR_REPO_URL reddit-test-main
cd reddit-test-main/core

# Option B: Upload via Files tab
# - Upload the entire 'core' folder via PythonAnywhere Files tab
```

### 3. Install Dependencies
Open a Bash console on PythonAnywhere:
```bash
cd ~/reddit-test-main/core
pip install --user -r requirements.txt
```

### 4. Update WSGI Configuration
Edit the `wsgi.py` file and replace `YOUR_USERNAME` with your PythonAnywhere username:
```python
project_home = '/home/YOUR_USERNAME/reddit-test-main/core'
```

### 5. Configure Environment Variables
Update the `.env` file with your production settings:
```bash
# Reddit API credentials (keep your existing values)
CLIENT_ID=your_client_id
CLIENT_SECRET=your_client_secret
USER_AGENT=your_user_agent
REDIRECT_URI=https://YOUR_USERNAME.pythonanywhere.com
REDDIT_USERNAME=your_username

# Database settings (SQLite works fine on PythonAnywhere)
DB_MAX_POSTS=10000
AUTO_EXPIRE_DAYS=7
AUTO_UNASSIGN_HOURS=24

# Django settings
DEBUG=False
ALLOWED_HOSTS=YOUR_USERNAME.pythonanywhere.com
SECRET_KEY=generate_a_new_secret_key_here
```

### 6. Run Migrations
```bash
cd ~/reddit-test-main/core
python manage.py migrate
```

### 7. Create Superuser (Optional)
```bash
python manage.py createsuperuser
```

### 8. Initialize Keywords
```bash
python scripts/init_keywords.py
```

### 9. Configure PythonAnywhere Web App

#### A. Create Web App
1. Go to "Web" tab in PythonAnywhere dashboard
2. Click "Add a new web app"
3. Choose "Manual configuration" (not Django)
4. Select Python version (3.12 or latest available)

#### B. Configure WSGI File
1. In the Web tab, find "Code" section
2. Click on "WSGI configuration file" link
3. Replace ALL content with:

```python
import sys
import os

# Add your project directory to the sys.path
project_home = '/home/YOUR_USERNAME/reddit-test-main/core'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Import the FastAPI app
from main import app

# WSGI application
application = app
```

#### C. Configure Static Files
In the Web tab, under "Static files" section:
- URL: `/static/`
- Directory: `/home/YOUR_USERNAME/reddit-test-main/core/static/`

#### D. Configure Virtualenv (if needed)
If you're using a virtual environment:
- Virtualenv: `/home/YOUR_USERNAME/.virtualenvs/reddit-env`

### 10. Reload Web App
Click the green "Reload" button at the top of the Web tab

### 11. Test Your Deployment
Visit: `https://YOUR_USERNAME.pythonanywhere.com`

Test these endpoints:
- `/` - Frontend interface
- `/api` - API root
- `/docs` - API documentation
- `/health` - Health check
- `/admin/scheduler/status` - Scheduler status

## Important Notes

### Scheduler Configuration
⚠️ **Important:** PythonAnywhere free accounts don't support background tasks (APScheduler won't work automatically).

**Solutions:**
1. **Use Scheduled Tasks (Paid accounts only)**
   - Go to "Tasks" tab
   - Schedule: `/home/YOUR_USERNAME/reddit-test-main/core/scripts/run_crawler.py`
   - Frequency: Daily or custom

2. **Manual Trigger (Free accounts)**
   - Use the `/admin/run-crawler` endpoint to manually trigger crawls
   - Or create a cron-like task on another service that calls your API

### Database
- SQLite works fine for small/medium projects
- For production with high traffic, consider upgrading to MySQL
- PythonAnywhere provides MySQL databases on paid plans

### Security Checklist
- [ ] Set `DEBUG=False` in production
- [ ] Generate a new `SECRET_KEY`
- [ ] Update `ALLOWED_HOSTS` with your domain
- [ ] Keep `.env` file secure (don't commit to Git)
- [ ] Update `REDIRECT_URI` to your PythonAnywhere URL

## Troubleshooting

### Error: Module not found
```bash
# Make sure you're in the correct directory
cd ~/reddit-test-main/core
# Reinstall dependencies
pip install --user -r requirements.txt
```

### Error: Database errors
```bash
# Run migrations again
python manage.py migrate
```

### Error: Static files not loading
- Check Static Files configuration in Web tab
- Ensure path is correct: `/home/YOUR_USERNAME/reddit-test-main/core/static/`

### Scheduler not working
- Free accounts: Use manual trigger via `/admin/run-crawler`
- Paid accounts: Set up scheduled tasks in Tasks tab

## Updating Your App
```bash
cd ~/reddit-test-main/core
git pull  # If using Git
python manage.py migrate  # Run any new migrations
# Click "Reload" button in Web tab
```

## Need Help?
- PythonAnywhere Forums: https://www.pythonanywhere.com/forums/
- PythonAnywhere Help: https://help.pythonanywhere.com/
