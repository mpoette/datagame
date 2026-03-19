from django.db import models
from django.utils.text import slugify


class Exercise(models.Model):
    TOPIC_CHOICES = [
        ('data_processing', 'Traitement de données (pandas)'),
        ('machine_learning', 'Machine Learning (scikit-learn)'),
        ('visualization', 'Visualisation (matplotlib/seaborn)'),
    ]
    DIFFICULTY_CHOICES = [
        ('beginner', 'Débutant'),
        ('intermediate', 'Intermédiaire'),
        ('advanced', 'Avancé'),
    ]

    title = models.CharField(max_length=200, verbose_name='Titre')
    slug = models.SlugField(unique=True, max_length=220)
    description = models.TextField(verbose_name='Description (Markdown)')
    starter_code = models.TextField(verbose_name='Code de départ')
    solution_code = models.TextField(verbose_name='Solution')
    setup_code = models.TextField(
        blank=True,
        verbose_name='Code de mise en place (exécuté avant le code utilisateur)',
        help_text='Définit les variables df, X_train, etc. disponibles dans l\'exercice.',
    )
    topic = models.CharField(max_length=30, choices=TOPIC_CHOICES, verbose_name='Thème')
    difficulty = models.CharField(max_length=15, choices=DIFFICULTY_CHOICES, verbose_name='Difficulté')
    points = models.PositiveIntegerField(default=10, verbose_name='Points')
    time_limit_sec = models.PositiveIntegerField(default=10, verbose_name='Limite de temps (secondes)')
    is_published = models.BooleanField(default=False, verbose_name='Publié')
    order = models.PositiveIntegerField(default=0, verbose_name='Ordre d\'affichage')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['topic', 'difficulty', 'order']
        verbose_name = 'Exercice'
        verbose_name_plural = 'Exercices'

    def __str__(self):
        return f'[{self.get_difficulty_display()}] {self.title}'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class TestCase(models.Model):
    exercise = models.ForeignKey(Exercise, related_name='test_cases', on_delete=models.CASCADE)
    name = models.CharField(max_length=200, verbose_name='Nom du test')
    test_code = models.TextField(verbose_name='Code du test (assertions Python)')
    is_hidden = models.BooleanField(default=False, verbose_name='Test caché')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        verbose_name = 'Cas de test'
        verbose_name_plural = 'Cas de test'

    def __str__(self):
        return f'{self.exercise.title} — {self.name}'


class Hint(models.Model):
    exercise = models.ForeignKey(Exercise, related_name='hints', on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=1, verbose_name='Numéro de l\'indice')
    text = models.TextField(verbose_name='Texte de l\'indice (Markdown)')
    cost_points = models.PositiveIntegerField(default=2, verbose_name='Coût en points')

    class Meta:
        ordering = ['order']
        verbose_name = 'Indice'
        verbose_name_plural = 'Indices'

    def __str__(self):
        return f'{self.exercise.title} — Indice {self.order}'
