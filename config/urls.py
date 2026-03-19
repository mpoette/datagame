from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.exercises.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('progress/', include('apps.progress.urls')),
    path('api/', include('apps.sandbox.urls')),
    path('legal/privacy/', TemplateView.as_view(template_name='legal/privacy_policy.html'), name='privacy_policy'),
    path('legal/mentions/', TemplateView.as_view(template_name='legal/legal_notice.html'), name='legal_notice'),
]
