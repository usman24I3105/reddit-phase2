# How to Start the Django Server

## Quick Start

Open a **NEW terminal/command prompt** in the `core` directory and run:

```bash
python manage.py runserver 8000
```

Or use the batch file:
```bash
start_server.bat
```

## Expected Output

You should see:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

## Access Points

Once the server is running:
- **Frontend**: http://localhost:8000
- **API**: http://localhost:8000/api
- **Health Check**: http://localhost:8000/health

## Troubleshooting

If port 8000 is already in use:
```bash
python manage.py runserver 8001
```

Then access at: http://localhost:8001

## Features Available

1. **Dashboard** - View filtered posts
2. **Run Crawler** - Click "🔍 Run Crawler" button
3. **Keyword Display** - See matched keywords on each post
4. **API Endpoints** - All REST API endpoints working

