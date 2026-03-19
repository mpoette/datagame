from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label='Adresse e-mail',
        help_text='Utilisée uniquement pour la récupération de mot de passe.',
    )
    gdpr_consent = forms.BooleanField(
        required=True,
        label='J\'accepte la politique de confidentialité',
        error_messages={'required': 'Vous devez accepter la politique de confidentialité pour créer un compte.'},
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'gdpr_consent')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Pseudonyme'
        self.fields['username'].help_text = 'Votre identifiant public (pas votre nom réel).'
        self.fields['password1'].label = 'Mot de passe'
        self.fields['password2'].label = 'Confirmer le mot de passe'
