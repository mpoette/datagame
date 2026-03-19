from django.db import models
from django.conf import settings


class UserProgress(models.Model):
    STATUS_CHOICES = [
        ('not_started', 'Non commencé'),
        ('attempted', 'En cours'),
        ('passed', 'Réussi'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='progress_records',
    )
    exercise = models.ForeignKey(
        'exercises.Exercise',
        on_delete=models.CASCADE,
        related_name='user_progress',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    best_score = models.IntegerField(default=0)
    hints_used = models.PositiveIntegerField(default=0)
    solution_revealed = models.BooleanField(default=False)
    first_passed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('user', 'exercise')]
        verbose_name = 'Progression'
        verbose_name_plural = 'Progressions'

    def __str__(self):
        return f'{self.user.username} — {self.exercise.title} ({self.get_status_display()})'


class Submission(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    exercise = models.ForeignKey(
        'exercises.Exercise',
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    submitted_code = models.TextField()
    passed = models.BooleanField()
    score = models.IntegerField(default=0)
    stdout_output = models.TextField(blank=True)
    stderr_output = models.TextField(blank=True)
    test_results = models.JSONField(default=list)
    execution_time = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Soumission'
        verbose_name_plural = 'Soumissions'

    def __str__(self):
        status = 'OK' if self.passed else 'FAIL'
        return f'{self.user.username} — {self.exercise.title} [{status}]'
