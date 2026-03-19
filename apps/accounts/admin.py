from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_topic', 'gdpr_consent_date', 'created_at')
    list_filter = ('preferred_topic',)
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('gdpr_consent_date', 'created_at')
