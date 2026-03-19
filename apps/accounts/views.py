from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, View
from django.urls import reverse_lazy

from .forms import RegisterForm
from .models import UserProfile


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('exercise_list')

    def form_valid(self, form):
        user = form.save()
        UserProfile.objects.create(
            user=user,
            gdpr_consent_date=timezone.now(),
        )
        login(self.request, user)
        messages.success(self.request, f'Bienvenue, {user.username} ! Votre compte a été créé.')
        return redirect(self.success_url)


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/profile.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from apps.progress.models import UserProgress, Submission
        ctx['progress_records'] = UserProgress.objects.filter(
            user=self.request.user
        ).select_related('exercise').order_by('exercise__topic', 'exercise__order')
        ctx['total_submissions'] = Submission.objects.filter(user=self.request.user).count()
        ctx['passed_count'] = UserProgress.objects.filter(
            user=self.request.user, status='passed'
        ).count()
        return ctx


class DeleteAccountView(LoginRequiredMixin, View):
    def post(self, request):
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, 'Votre compte et toutes vos données ont été supprimés.')
        return redirect('exercise_list')
