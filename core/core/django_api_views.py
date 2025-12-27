"""
Additional Django views for admin endpoints and static files.
"""
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@require_http_methods(["GET"])
def api_root(request):
    """API root endpoint"""
    return JsonResponse({
        "message": "Reddit Crawler API",
        "status": "running",
        "version": "1.0.0"
    })


@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint"""
    return JsonResponse({
        "status": "healthy"
    })


@csrf_exempt
@require_http_methods(["POST"])
def run_crawler_manual(request):
    """
    Manually trigger the crawler.
    This endpoint runs the crawler immediately, bypassing the schedule.
    """
    try:
        logger.info("Manual crawler trigger requested")

        # Import here to avoid circular imports
        from src.scheduler.manual_crawler import run_crawler_sync

        result = run_crawler_sync()

        return JsonResponse({
            "status": "success",
            "message": "Crawler job completed",
            "result": result
        })
    except Exception as e:
        logger.error(f"Manual crawler trigger failed: {str(e)}", exc_info=True)
        return JsonResponse({
            "status": "error",
            "message": f"Failed to run crawler: {str(e)}"
        }, status=500)


@require_http_methods(["GET"])
def scheduler_status(request):
    """Get scheduler status (always returns manual mode for PythonAnywhere)"""
    return JsonResponse({
        "status": "manual_mode",
        "running": False,
        "message": "Scheduler disabled on PythonAnywhere. Use /admin/run-crawler to trigger manually."
    })


def serve_index(request):
    """Serve index.html for the frontend"""
    static_dir = Path(settings.BASE_DIR) / "static"
    index_path = static_dir / "index.html"

    if index_path.exists():
        with open(index_path, 'r', encoding='utf-8') as f:
            return HttpResponse(f.read(), content_type='text/html')

    return JsonResponse({
        "message": "Reddit Crawler API",
        "status": "running",
        "docs": "/api",
        "health": "/health"
    })
