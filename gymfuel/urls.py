from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse


def healthz(_request):
    return JsonResponse({'status': 'ok'})

urlpatterns = [
    path('healthz', healthz),
    path('admin/', admin.site.urls),
    path('api/v1/auth/',          include('apps.accounts.urls')),
    path('api/v1/profile/',       include('apps.profiles.urls')),
    path('api/v1/ai/',            include('apps.ai_engine.urls')),
    path('api/v1/meals/',         include('apps.meals.urls')),
    path('api/v1/water/',         include('apps.water.urls')),
    path('api/v1/steps/',         include('apps.steps.urls')),
    path('api/v1/notifications/', include('apps.notifications.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
