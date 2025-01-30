from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.shortcuts import redirect, render
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views import View
from django.views.generic.edit import FormView
from polls.forms import PollMonkeyUserCreationForm
from polls.models import Quiz, User, Question


class LoginProhibitedMixin:
    redirect_url = "/"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)


class LoginView(LoginProhibitedMixin, View):
    redirect_url = '/home/'
    template_name = 'login.html'

    def get(self, request, *args, **kwargs):
        form = AuthenticationForm()
        return render(request, self.template_name, {'form':form})

    def post(self, request, *args, **kwargs):
        username = request.POST.get('username') 
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect(self.redirect_url)

        form = AuthenticationForm(data=request.POST)
        return render(request, self.template_name, {'form':form})


def logout_view(request):
    logout(request)
    return redirect('home')


class SignupView(LoginProhibitedMixin, FormView):
    form_class = PollMonkeyUserCreationForm
    template_name = 'signup.html'
    redirect_url = "/login/"
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)


class HomeView(View):
    template_name = 'home.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {'Role': User.Role})


class HistoryView(View):
    template_name = 'history.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return render(request, self.template_name)
        return redirect('login')

  
def quizRoom(request, hostName):
    return render(request,'webSockets/quizRoom.html', {'hostName':hostName})

  
def quizController(request, hostName):
    if request.user.is_authenticated:
        hostName = request.user.username
        return render(request, 'webSockets/quizController.html', {'hostName': hostName})
    else: 
        return redirect('login')
    
class SearchQuizzes(View):
    template_name = 'searchQuiz.html'

    def get(self, request, *args, **kwargs):
        query = request.GET.get('quizSearch', '')
        quizzes = Quiz.objects.filter(title__icontains=query) if query else Quiz.objects.all()
        return render(request, self.template_name, {'quizzes': quizzes, 'query': query})
    
class ViewQuiz(View):
    template_name = 'quizView.html'
    def get(self, request, quiz_id, *args, **kwargs):
        quiz = Quiz.objects.get(id=quiz_id)
        questions = Question.objects.filter(quiz=quiz)
        return render(request, self.template_name, {'quiz': quiz, 'questions': questions})

