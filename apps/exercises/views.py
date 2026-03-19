import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.generic import ListView, DetailView, View

from .models import Exercise, Hint
from apps.progress.models import UserProgress


class ExerciseListView(ListView):
    model = Exercise
    template_name = 'exercises/list.html'
    context_object_name = 'exercises'

    def get_queryset(self):
        qs = Exercise.objects.filter(is_published=True)
        topic = self.request.GET.get('topic')
        difficulty = self.request.GET.get('difficulty')
        if topic:
            qs = qs.filter(topic=topic)
        if difficulty:
            qs = qs.filter(difficulty=difficulty)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['topic_filter'] = self.request.GET.get('topic', '')
        ctx['difficulty_filter'] = self.request.GET.get('difficulty', '')
        ctx['topic_choices'] = Exercise.TOPIC_CHOICES
        ctx['difficulty_choices'] = Exercise.DIFFICULTY_CHOICES

        # Progression de l'utilisateur connecté
        if self.request.user.is_authenticated:
            user_progress = UserProgress.objects.filter(user=self.request.user)
            ctx['passed_ids'] = set(
                p.exercise_id for p in user_progress if p.status == 'passed'
            )
            ctx['attempted_ids'] = set(
                p.exercise_id for p in user_progress if p.status == 'attempted'
            )
        return ctx


class ExerciseDetailView(DetailView):
    model = Exercise
    template_name = 'exercises/detail.html'
    context_object_name = 'exercise'

    def get_queryset(self):
        return Exercise.objects.filter(is_published=True)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        exercise = self.object
        # Tests visibles uniquement
        ctx['visible_tests'] = exercise.test_cases.filter(is_hidden=False)
        ctx['hints'] = exercise.hints.all()

        if self.request.user.is_authenticated:
            progress, _ = UserProgress.objects.get_or_create(
                user=self.request.user,
                exercise=exercise,
                defaults={'status': 'not_started'},
            )
            ctx['progress'] = progress
        return ctx


class HintRevealView(LoginRequiredMixin, View):
    def get(self, request, slug, order):
        exercise = get_object_or_404(Exercise, slug=slug, is_published=True)
        hint = get_object_or_404(Hint, exercise=exercise, order=order)

        progress, _ = UserProgress.objects.get_or_create(
            user=request.user,
            exercise=exercise,
            defaults={'status': 'attempted'},
        )
        progress.hints_used = max(progress.hints_used, order)
        if progress.status == 'not_started':
            progress.status = 'attempted'
        progress.save()

        return JsonResponse({
            'text': hint.text,
            'cost_points': hint.cost_points,
            'order': hint.order,
        })


class SolutionRevealView(LoginRequiredMixin, View):
    def get(self, request, slug):
        exercise = get_object_or_404(Exercise, slug=slug, is_published=True)

        progress, _ = UserProgress.objects.get_or_create(
            user=request.user,
            exercise=exercise,
            defaults={'status': 'attempted'},
        )
        progress.solution_revealed = True
        if progress.status == 'not_started':
            progress.status = 'attempted'
        progress.save()

        return JsonResponse({'solution_code': exercise.solution_code})
