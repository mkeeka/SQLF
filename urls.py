# urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("<str:hostName>/", views.quizRoom, name='quizRoom'),
    path("quizControl/<str:hostName>/", views.quizController, name='quizController'),
]
