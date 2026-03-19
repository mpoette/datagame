import json
import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.utils import timezone
from django.views import View
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator

from apps.exercises.models import Exercise
from apps.progress.models import UserProgress, Submission
from .validators import validate_code
from .executor import run_code

logger = logging.getLogger(__name__)


@method_decorator(ratelimit(key='user', rate='10/m', block=True), name='dispatch')
class ExecuteCodeView(LoginRequiredMixin, View):

    def post(self, request):
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON invalide'}, status=400)

        user_code = data.get('code', '')
        exercise_slug = data.get('exercise_slug', '')

        if not user_code or not exercise_slug:
            return JsonResponse({'error': 'Paramètres manquants'}, status=400)

        # Récupérer l'exercice
        try:
            exercise = Exercise.objects.prefetch_related('test_cases').get(
                slug=exercise_slug, is_published=True
            )
        except Exercise.DoesNotExist:
            return JsonResponse({'error': 'Exercice introuvable'}, status=404)

        # Couche 1 : Validation AST
        violations = validate_code(user_code)
        if violations:
            return JsonResponse({
                'passed': False,
                'stdout': '',
                'stderr': '',
                'test_results': [],
                'error': 'safety_violation',
                'violations': violations,
                'execution_time': 0,
                'score': 0,
            })

        # Couche 2 : Exécution sandbox
        test_cases = [
            {'name': tc.name, 'test_code': tc.test_code}
            for tc in exercise.test_cases.all()
        ]

        result = run_code(
            user_code=user_code,
            setup_code=exercise.setup_code,
            test_cases=test_cases,
            timeout=exercise.time_limit_sec,
        )

        # Calculer le score
        progress, _ = UserProgress.objects.get_or_create(
            user=request.user,
            exercise=exercise,
            defaults={'status': 'attempted'},
        )
        hints_penalty = progress.hints_used * 2
        score = exercise.points - hints_penalty if result['passed'] else 0
        score = max(score, 0)
        result['score'] = score

        # Sauvegarder la soumission
        Submission.objects.create(
            user=request.user,
            exercise=exercise,
            submitted_code=user_code,
            passed=result['passed'],
            score=score,
            stdout_output=result.get('stdout', ''),
            stderr_output=result.get('stderr', ''),
            test_results=result.get('test_results', []),
            execution_time=result.get('execution_time', 0),
        )

        # Mettre à jour la progression
        if result['passed']:
            progress.status = 'passed'
            if score > progress.best_score:
                progress.best_score = score
            if not progress.first_passed_at:
                progress.first_passed_at = timezone.now()
        else:
            if progress.status != 'passed':
                progress.status = 'attempted'
        progress.save()

        logger.info(
            'user=%s exercise=%s passed=%s score=%d time=%.2fs',
            request.user.username, exercise_slug,
            result['passed'], score, result.get('execution_time', 0),
        )

        return JsonResponse(result)
