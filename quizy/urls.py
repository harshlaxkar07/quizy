"""
URL configuration for quizy project.
"""
from django.contrib import admin
from django.urls import path, include 
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('/quiz')),
    path('quiz/', include('quiz.urls'), name='quiz'),
    path('user_account/', include('user_account.urls'), name='user_account'),
]