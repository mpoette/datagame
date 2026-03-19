from django.contrib import admin
from .models import UserProgress, Submission


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'exercise', 'status', 'best_score', 'hints_used', 'first_passed_at')
    list_filter = ('status', 'exercise__topic', 'exercise__difficulty')
    search_fields = ('user__username', 'exercise__title')
    readonly_fields = ('first_passed_at', 'updated_at')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'exercise', 'passed', 'score', 'execution_time', 'created_at')
    list_filter = ('passed', 'exercise__topic')
    search_fields = ('user__username', 'exercise__title')
    readonly_fields = ('created_at',)
