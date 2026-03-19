from django.urls import path
from . import views

urlpatterns = [
    path('execute/', views.ExecuteCodeView.as_view(), name='execute_code'),
]
