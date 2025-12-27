"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core import django_api_views

urlpatterns = [
    # Admin panel
    path('admin/', admin.site.urls),

    # API endpoints
    path('api/', include('src.api.django_urls')),
    path('api', django_api_views.api_root, name='api-root'),

    # Health and admin endpoints
    path('health', django_api_views.health_check, name='health'),
    path('admin/run-crawler', django_api_views.run_crawler_manual, name='run-crawler'),
    path('admin/scheduler/status', django_api_views.scheduler_status, name='scheduler-status'),

    # Django REST framework auth (optional)
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),

    # Root - serve frontend
    path('', django_api_views.serve_index, name='index'),
]

# Serve static files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
