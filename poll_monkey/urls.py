"""
URL configuration for poll_monkey project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin

from django.shortcuts import redirect
from polls.views import AddQuestionsView, CreateQuizView, CustomLoginView, SearchQuizzes, ViewQuiz, SignupView, HomeView, HistoryView, ProfileView, PasswordChangeView, logout_view, quizRoom, quizController, runQuiz
from django.urls import path


urlpatterns = [
    path('admin/', admin.site.urls),
    path('home/', HomeView.as_view(), name='home'),
    path('history/', HistoryView.as_view(), name='history'),
    path('logout/', logout_view, name='logout'),
    path('accounts/login/', CustomLoginView.as_view(), name='login'),
    path('signup/', SignupView.as_view(), name='signup'),
    path('', lambda request: redirect('home'), name='root'),
    path('polls/<str:hostName>/', quizRoom, name='quizRoom'),
    path('polls/quizControl/<str:hostName>/', quizController, name='quizController'),
    path('search/', SearchQuizzes.as_view(), name='searchQuizzes'),
    path('search/<int:quiz_id>/', ViewQuiz.as_view(), name='quizDetails'),
    path('profile/', ProfileView.as_view(), name='editProfile'),
    path('password/', PasswordChangeView.as_view(), name='changePassword'),
    path('create/', CreateQuizView.as_view(), name='create_quiz'),
    path('quiz/<int:quiz_id>/add_questions/', AddQuestionsView.as_view(), name='add_questions'),
    path('runQuiz/<int:quiz_id>', runQuiz, name='runQuiz'),
]
