from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.db.models import Sum, Count, Q
from django.views.generic import TemplateView

from .models import UserProgress, Submission
from apps.exercises.models import Exercise


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'progress/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        progress_records = UserProgress.objects.filter(user=user).select_related('exercise')

        ctx['total_exercises'] = Exercise.objects.filter(is_published=True).count()
        ctx['passed_count'] = progress_records.filter(status='passed').count()
        ctx['attempted_count'] = progress_records.filter(status='attempted').count()
        ctx['total_points'] = progress_records.aggregate(
            total=Sum('best_score')
        )['total'] or 0
        ctx['recent_submissions'] = Submission.objects.filter(user=user).select_related('exercise')[:10]

        # Progression par thème
        topics = {}
        for topic_key, topic_label in Exercise.TOPIC_CHOICES:
            total = Exercise.objects.filter(is_published=True, topic=topic_key).count()
            passed = progress_records.filter(status='passed', exercise__topic=topic_key).count()
            topics[topic_key] = {
                'label': topic_label,
                'total': total,
                'passed': passed,
                'pct': int(passed / total * 100) if total else 0,
            }
        ctx['topics'] = topics

        return ctx


class LeaderboardView(TemplateView):
    template_name = 'progress/leaderboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        leaderboard = (
            UserProgress.objects
            .filter(status='passed')
            .values('user__username')
            .annotate(
                total_score=Sum('best_score'),
                exercises_passed=Count('id'),
            )
            .order_by('-total_score')[:20]
        )
        ctx['leaderboard'] = leaderboard
        return ctx
