from django.db import models
from django.conf import settings


class UserProfile(models.Model):
    TOPIC_CHOICES = [
        ('data_processing', 'Traitement de données'),
        ('machine_learning', 'Machine Learning'),
        ('visualization', 'Visualisation'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    preferred_topic = models.CharField(max_length=30, choices=TOPIC_CHOICES, blank=True)
    bio = models.TextField(blank=True, max_length=500)
    gdpr_consent_date = models.DateTimeField(
        help_text='Horodatage du consentement RGPD lors de l\'inscription',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Profil utilisateur'
        verbose_name_plural = 'Profils utilisateurs'

    def __str__(self):
        return f'Profil de {self.user.username}'
