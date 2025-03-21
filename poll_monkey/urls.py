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

from polls.views import AddQuestionsView, CopyQuizView, CreateQuizView, CustomLoginView, DeleteQuestionView, DeleteQuizView, SearchQuizzes, SelectQuestionTypeView, UpdateQuestionView, UpdateQuizView, ViewQuiz, SignupView, HomeView, HistoryView, ProfileView, PasswordChangeView, get_CSV, logout_view, quizRoom, quizController, run_quiz_view, runQuizButtons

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
    path('polls/quizController/<str:hostName>/', quizController, name='quizController'),
    path('quizButtons/', runQuizButtons, name='runQuizButtons'),
    path('search/', SearchQuizzes.as_view(), name='searchQuizzes'),
    path('search/<int:quiz_id>/', ViewQuiz.as_view(), name='quizDetails'),
    path('profile/', ProfileView.as_view(), name='editProfile'),
    path('password/', PasswordChangeView.as_view(), name='changePassword'),
    path('run-quiz/<int:quiz_id>', run_quiz_view, name='run_quiz'),
    path('create-quiz/', CreateQuizView.as_view(), name='create_quiz'),
    path('quiz/<int:quiz_id>/select-question-type/', SelectQuestionTypeView.as_view(), name='select_question_type'),
    path('quiz/<int:quiz_id>/add-question/<str:question_type>/', AddQuestionsView.as_view(), name='add_question'),
    path('quiz/<int:quiz_id>/add-questions/', AddQuestionsView.as_view(), name='add_questions'),
    path('get_CSV/<int:quiz_id>', get_CSV.as_view(), name='export_quiz_csv'),
    path('quiz/<int:quiz_id>/edit/', UpdateQuizView.as_view(), name='update_quiz'),
    path('quiz/<int:quiz_id>/question/<uuid:question_id>/edit/', UpdateQuestionView.as_view(), name='update_question'),
    path('quiz/<int:quiz_id>/delete/', DeleteQuizView.as_view(), name='delete_quiz'),
    path('quiz/<int:quiz_id>/question/<uuid:question_id>/delete/', DeleteQuestionView.as_view(), name='delete_question'),
    path('quiz/<int:quiz_id>/copy/', CopyQuizView.as_view(), name='copy_quiz'),
]
