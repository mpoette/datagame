from django.urls import path
from . import views

urlpatterns = [
    path('', views.ExerciseListView.as_view(), name='exercise_list'),
    path('exercises/<slug:slug>/', views.ExerciseDetailView.as_view(), name='exercise_detail'),
    path('exercises/<slug:slug>/hint/<int:order>/', views.HintRevealView.as_view(), name='hint_reveal'),
    path('exercises/<slug:slug>/solution/', views.SolutionRevealView.as_view(), name='solution_reveal'),
]
