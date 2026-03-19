from django.contrib import admin
from .models import Exercise, TestCase, Hint


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 2
    fields = ('name', 'test_code', 'is_hidden', 'order')


class HintInline(admin.TabularInline):
    model = Hint
    extra = 1
    fields = ('order', 'text', 'cost_points')


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'difficulty', 'points', 'is_published', 'order')
    list_filter = ('topic', 'difficulty', 'is_published')
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ('is_published', 'order')
    inlines = [TestCaseInline, HintInline]
    fieldsets = (
        ('Informations générales', {
            'fields': ('title', 'slug', 'topic', 'difficulty', 'points', 'time_limit_sec', 'is_published', 'order')
        }),
        ('Contenu', {
            'fields': ('description', 'setup_code', 'starter_code', 'solution_code')
        }),
    )


@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ('name', 'exercise', 'is_hidden', 'order')
    list_filter = ('is_hidden', 'exercise__topic')
    search_fields = ('name', 'exercise__title')


@admin.register(Hint)
class HintAdmin(admin.ModelAdmin):
    list_display = ('exercise', 'order', 'cost_points')
    list_filter = ('exercise__topic',)
