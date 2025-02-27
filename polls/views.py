from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.mail.backends import console
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic.edit import FormView, UpdateView
from polls.forms import PollMonkeyPasswordChangeForm, PollMonkeyUserCreationForm, ProfileForm, QuestionForm, QuizForm
from polls.models import Quiz, User, Question
from django.core.cache import cache
import json



class LoginProhibitedMixin:
    redirect_url = "/"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)


class CustomLoginView(LoginProhibitedMixin, LoginView):
    template_name = 'login.html'

    def get(self, request, *args, **kwargs):
        form = AuthenticationForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect(self.get_redirect_url())

        form = AuthenticationForm(data=request.POST)
        return render(request, self.template_name, {'form': form})

    def get_redirect_url(self):
        return self.request.GET.get("next", reverse_lazy("home"))


def logout_view(request):
    logout(request)
    return redirect('home')


class SignupView(LoginProhibitedMixin, FormView):
    form_class = PollMonkeyUserCreationForm
    template_name = 'signup.html'

    redirect_url = "/home/"
    success_url = reverse_lazy('home')
    
    def form_valid(self, form):
        user = form.save()
        messages.success(self.request, f"Account created for {user.username}")
        login(self.request, user)
        return super().form_valid(form)


class PasswordChangeView(LoginRequiredMixin, FormView):
    form_class = PollMonkeyPasswordChangeForm
    template_name = 'passwordChange.html'
    redirect_url = "/login/"
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Password changed successfully")
        return super().form_valid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


selectedQuiz = {}

class HomeView(View):
    template_name = 'home.html'

    def get(self, request, *args, **kwargs):
        messages = []
        quizzes = []
        cache_key = f"recent_quizzes_{request.user.id}"
        rec = cache.get(cache_key, [])
        for quiz in rec:
            quiz.refresh_from_db()

        if request.user.is_authenticated:
            if request.user.role == User.Role.TEACHER:   
                quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')
                
            ## Temporary quiz selection
            selectedQuiz[request.user.username] = 4

        else:
            messages = [
                {"text": "Log in to start quiz", "link": "/accounts/login/"},
                {"text": "Create a new quiz", "link": "/"},
                {"text": "Join a quiz now", "link": "/home/"},
            ]
        return render(request, self.template_name, {'Role': User.Role, 'labels': messages, "quizzes": quizzes, "rec": rec})


class HistoryView(LoginRequiredMixin, View):
    template_name = 'history.html'

    def get(self, request, *args, **kwargs):
        forbidden_message = f"The currently logged in user, {request.user.username}, does not have sufficient permissions to view this page"
        if request.user.role == User.Role.TEACHER:
            return HttpResponseForbidden(forbidden_message.encode('utf-8'))
        return render(request, self.template_name)


authorisedHosts = []


def quizRoom(request, hostName):
    environment = settings.ENVIRONMENT
    return render(request, 'webSockets/quizRoom.html',
                  {'hostName': hostName, 'authorisedHosts': json.dumps(authorisedHosts), 'environment': environment})


def quizController(request, hostName):
    if request.user.is_authenticated:
        hostName = request.user.username
        environment = settings.ENVIRONMENT
        authorisedHosts.append(hostName)
        return render(request, 'webSockets/quizController.html', {'hostName': hostName, 'environment': environment})
    else:
        return redirect('login')

def runQuiz(request, quiz_id):
    selectedQuiz[request.user.username] = quiz_id
    return redirect('quizController', hostName=request.user.username)


class SearchQuizzes(LoginRequiredMixin, View):
    template_name = 'searchQuiz.html'

    def get(self, request, *args, **kwargs):
        if request.user.role == User.Role.STUDENT:
            forbidden_message = f"The currently logged-in user, {request.user.username}, does not have sufficient permissions to view this page"
            return HttpResponseForbidden(forbidden_message.encode('utf-8'))

        query = request.GET.get('quizSearch', '').strip()
        page_number = request.GET.get('page', 1)

        try:
            page_number = int(page_number)
        except ValueError:
            page_number = 1, 1

        quizzes = list(Quiz.objects.filter(title__icontains=query)) if query else list(Quiz.objects.all())

        QUIZZES_PER_PAGE = 18

        paginator = Paginator(quizzes, QUIZZES_PER_PAGE)
        page_object = paginator.get_page(page_number)
        top_quizzes = Quiz.objects.all().order_by('-hits')
        users_quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')

        context = {
            'page_object': page_object,
            'quiz_all': top_quizzes,
            'quiz_user': users_quizzes,
            'query': query,
        }

        return render(request, self.template_name, context)


class ViewQuiz(LoginRequiredMixin, View):
    template_name = 'quizView.html'

    def get(self, request, quiz_id, *args, **kwargs):
        forbidden_message = f"The currently logged in user, {request.user.username}, does not have sufficient permissions to view this page"
        if request.user.role == User.Role.STUDENT:
            return HttpResponseForbidden(forbidden_message.encode('utf-8'))

        quiz = Quiz.objects.get(id=quiz_id)
        quiz.hits += 1
        quiz.save()

        questions = Question.objects.filter(quiz=quiz)
        cache_key = f"recent_quizzes_{request.user.id}"
        recent_quizzes = cache.get(cache_key, [])
        CACHE_EXP_DAYS = 1

        if quiz not in recent_quizzes:
            recent_quizzes.append(quiz)
            cache.set(cache_key, recent_quizzes, timeout=86400*CACHE_EXP_DAYS)
        return render(request, self.template_name, {'quiz': quiz, 'questions': questions})


class ProfileView(LoginRequiredMixin, UpdateView):
    template_name = 'editProfile.html'
    form_class = ProfileForm
    success_url = reverse_lazy('home')

    def get_object(self, queryset=None):
        return self.request.user

    def get_initial(self):
        user = self.request.user

        return {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "email": user.email
        }


class CreateQuizView(LoginRequiredMixin, View):
    def post(self, request):
        quiz_form = QuizForm(request.POST)
        if quiz_form.is_valid():
            quiz = quiz_form.save(commit=False)
            quiz.created_by = request.user
            quiz.save()
            return redirect('add_questions', quiz_id=quiz.id)
        return render(request, 'create-quiz.html', {'quiz_form': quiz_form})

    def get(self, request):
        quiz_form = QuizForm()
        return render(request, 'create-quiz.html', {'quiz_form': quiz_form})


class AddQuestionsView(LoginRequiredMixin, View):
    def dispatch(self, request, *args, **kwargs):
        quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        if quiz.created_by != request.user:
            messages.error(request, "You are not allowed to add questions to this quiz!")
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, quiz_id):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        question_form = QuestionForm(request.POST)
        if question_form.is_valid():
            question = question_form.save(commit=False)
            question.quiz = quiz
            question.save()
            messages.success(request, "Question added successfully!")
            return redirect('add_questions', quiz_id=quiz.id)
        messages.error(request, "This question is invalid, please ensure that you have marked at least one option as correct.")
        return render(request, 'add-questions.html', 
                     {'question_form': question_form, 'quiz': quiz})

    def get(self, request, quiz_id):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        question_form = QuestionForm(initial={'quiz': quiz})
        return render(request, 'add-questions.html', 
                     {'question_form': question_form, 'quiz': quiz})

