from django.conf import settings
from django.shortcuts import redirect, render
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views import View
from django.views.generic.edit import FormView

# Create your views here.
class LoginProhibitedMixin:
    redirect_url = "/"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)


class LoginView(LoginProhibitedMixin, View):
    redirect_url = '/dashboard/'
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
    return redirect('login')

class DashboardView(View):
    template_name = 'dashboard.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return render(request, self.template_name)
        return redirect('login')

class SignupView(LoginProhibitedMixin, FormView):
    form_class = UserCreationForm
    template_name = 'signup.html'
    redirect_url = "/login/"
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)





