from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('set-config/', views.set_quiz_config, name='set_quiz_config'),  # New!
    path('quiz/<int:category_id>/', views.quiz_view, name='quiz_view'),
]
