import csv
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic.edit import FormView, UpdateView
from polls.forms import PollMonkeyPasswordChangeForm, PollMonkeyUserCreationForm, ProfileForm, QuizForm
from polls.forms.QuizCreationForms import DragDropQuestionForm, MultipleChoiceQuestionForm, QuestionTypeForm, WrittenQuestionForm, SubjectForm
from polls.models.Quiz import MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion
from polls.models.Quiz import Quiz
from polls.models.User import User
from polls.models.QuestionResponse import QuestionDragDropResponse, QuestionMCQResponse, QuestionWrittenResponse
from django.core.cache import cache
import json

#Assigns the quiz to the hostname which is passed to the consumer
selectedQuiz = {}

#Prevents students from joing rooms which haven't been started
authorisedHosts = []

class LoginProhibitedMixin:
    """Mixin to prevent logged in users from accessing a view"""
    redirect_url = "/"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)


class TeacherRequiredMixin:
    """Mixin to restrict access to teachers only"""
    def dispatch(self, request, *args, **kwargs):
        if request.user.role != 'teacher':
            return HttpResponseForbidden("You must be a teacher to access this page.")
        return super().dispatch(request, *args, **kwargs)


class CustomLoginView(LoginProhibitedMixin, LoginView):
    """Custom login view which redirects to the home page after login"""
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
    """Logout view which redirects to the home page after logout"""
    logout(request)
    return redirect('home')


class SignupView(LoginProhibitedMixin, FormView):
    """Signup view for user registration"""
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
    """View to change the user's password"""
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

# Holds the selected quiz for each user


class HomeView(View):
    """Home view to display the home page."""
    template_name = 'home.html'

    def get(self, request, *args, **kwargs):
        messages = []
        quizzes = []
        cache_key = f"recent_quizzes_{request.user.id}"
        rec = cache.get(cache_key, [])  # Get the recent quizzes from cache

        # Filter out deleted quizzes
        valid_rec = []
        for quiz in rec:
            try:
                quiz.refresh_from_db()
                valid_rec.append(quiz)  # Only add quizzes that still exist
            except Quiz.DoesNotExist:
                continue  # Skip deleted quizzes

        if request.user.is_authenticated:
            if request.user.role == User.Role.TEACHER:
                quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')
                
            # Temporary quiz selection
            # selectedQuiz[request.user.username] = 4

        else:
            messages = [
                {"text": "Log in to start quiz", "link": "/accounts/login/"},
                {"text": "Create a new quiz", "link": "/create-quiz"},
                {"text": "Join a quiz now", "link": "/home/"},
            ]
        
        return render(request, self.template_name, {
            'Role': User.Role,
            'labels': messages,
            "quizzes": quizzes,
            "rec": valid_rec  # Use the updated list
        })

def quizRoom(request, hostName):
    """View to display the quiz to the student."""
    environment = settings.ENVIRONMENT
    return render(request, 'webSockets/quizRoom.html',
                  {'hostName': hostName, 'authorisedHosts': json.dumps(authorisedHosts), 'environment': environment})

def runQuizButtons(request):
    """View to display the quiz for students on the teachers computer."""
    return render(request, 'webSockets/quizButtons.html')


def quizController(request, hostName):
    """View to display the quiz controller for the teacher."""
    if request.user.is_authenticated:
        hostName = request.user.username
        environment = settings.ENVIRONMENT
        authorisedHosts.append(hostName)

        if hostName not in selectedQuiz:
            return redirect('home')
        
        quiz = Quiz.objects.get(id=selectedQuiz[hostName])
        return render(request, 'webSockets/quizController.html', {'hostName': hostName, 'environment': environment, 'quiz': quiz})
    else:
        return redirect('login')

def run_quiz_view(request, quiz_id):
    """View to run a quiz."""
    quiz = Quiz.objects.get(id=quiz_id)
    quiz.hits += 1
    quiz.save()

    selectedQuiz[request.user.username] = quiz_id
    return redirect('quizController', hostName=request.user.username)


class SearchQuizzes(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to search through quizzes."""
    template_name = 'searchQuiz.html'

    def get(self, request, *args, **kwargs):
        query = request.GET.get('quizSearch', '').strip()
        subject = request.GET.get('subject', '').strip()
        page_number = request.GET.get('page', 1)
       
        subject_form = SubjectForm(initial={'subject': subject})

        try:
            page_number = int(page_number)
        except ValueError:
            page_number = 1, 1

        quizzes = list(Quiz.objects.filter(title__icontains=query)) if query else list(Quiz.objects.all())
        quizzes = list(filter(lambda q: q.subject == subject, quizzes)) if subject else quizzes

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
            'subject_form': subject_form,
        }

        return render(request, self.template_name, context)    

class ViewQuiz(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to display the quiz details."""
    template_name = 'quizView.html'

    def get(self, request, quiz_id, *args, **kwargs):
        quiz = Quiz.objects.get(id=quiz_id)

        drag_drop_questions = DragDropQuestion.objects.filter(quiz=quiz)
        multiple_choice_questions = MultipleChoiceQuestion.objects.filter(quiz=quiz)
        written_questions = WrittenQuestion.objects.filter(quiz=quiz)

        context = {'quiz': quiz, 'drag_drop_questions': drag_drop_questions, 
                   'multiple_choice_questions': multiple_choice_questions, 'written_questions': written_questions}

        cache_key = f"recent_quizzes_{request.user.id}"
        recent_quizzes = cache.get(cache_key, [])
        CACHE_EXP_DAYS = 1

        if quiz not in recent_quizzes:
            recent_quizzes.append(quiz)
            cache.set(cache_key, recent_quizzes, timeout=86400*CACHE_EXP_DAYS)
        
        return render(request, self.template_name, context)


class ProfileView(LoginRequiredMixin, UpdateView):
    """View to display (and allow edits to) the user's profile."""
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
    

class CreateQuizView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to create a new quiz."""
    template_name = 'create-quiz.html'

    def post(self, request):
        quiz_form = QuizForm(request.POST)
        if quiz_form.is_valid():
            quiz = quiz_form.save(commit=False)
            quiz.created_by = request.user
            quiz.save()
            messages.success(request, "Quiz created successfully!")
            return redirect('add_questions', quiz_id=quiz.id)
        return render(request, self.template_name, {'quiz_form': quiz_form})
    
    def get(self, request):
        quiz_form = QuizForm()
        return render(request, self.template_name, {'quiz_form': quiz_form})


class SelectQuestionTypeView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to select the type of question to add to a quiz."""
    template_name = 'select-question-type.html'

    def dispatch(self, request, *args, **kwargs):
        quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        if quiz.created_by != request.user:
            messages.error(request, "You are not allowed to add questions to this quiz!")
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, quiz_id):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        question_type_form = QuestionTypeForm()
        return render(request, self.template_name, {
            'question_type_form': question_type_form,
            'quiz': quiz
        })

    def post(self, request, quiz_id):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        question_type_form = QuestionTypeForm(request.POST)
        
        if question_type_form.is_valid():
            question_type = question_type_form.cleaned_data['question_type']
            return redirect('add_question', quiz_id=quiz.id, question_type=question_type)
        
        return render(request, self.template_name, {
            'question_type_form': question_type_form,
            'quiz': quiz
        })


class AddQuestionsView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to add questions to a quiz."""
    template_name = 'add-questions.html'

    def dispatch(self, request, *args, **kwargs):
        quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        if quiz.created_by != request.user:
            messages.error(request, "You are not allowed to add questions to this quiz!")
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, quiz_id, question_type=None):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        
        if not question_type:
            return redirect('select_question_type', quiz_id=quiz_id)
        
        form = self._get_form_for_type(question_type, quiz=quiz)
        
        context = {
            'quiz': quiz,
            'question_form': form,
            'question_type': question_type
        }
        
        return render(request, self.template_name, context)

    def post(self, request, quiz_id, question_type):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        
        form = self._get_form_for_type(question_type, data=request.POST, quiz=quiz)
        
        if form.is_valid():
            question = form.save(commit=False)
            question.quiz = quiz
            question.save()
            
            # Redirect based on what the user wants to do next
            if 'add_another' in request.POST:
                messages.success(request, "Question added successfully!")
                return redirect('select_question_type', quiz_id=quiz.id)
            else:
                messages.success(request, "Quiz saved successfully!")
                return redirect('quizDetails', quiz_id=quiz.id)
        
        context = {
            'quiz': quiz,
            'question_form': form,
            'question_type': question_type
        }
        
        return render(request, self.template_name, context)
    
    def _get_form_for_type(self, question_type, data=None, quiz=None):
        """Helper method to get the appropriate form based on question type"""
        if question_type == 'MCQ':
            return MultipleChoiceQuestionForm(data=data, quiz=quiz)
        elif question_type == 'DRAG_DROP':
            return DragDropQuestionForm(data=data, quiz=quiz)
        elif question_type == 'WRITTEN':
            return WrittenQuestionForm(data=data, quiz=quiz)
        else:
            raise ValueError(f"Unknown question type: {question_type}")


class get_CSV(LoginRequiredMixin,TeacherRequiredMixin, View):
    """View to get the CSV file of the quiz results."""

    def get(self, request, quiz_id):
        try:
            quiz = Quiz.objects.get(id=quiz_id)
            host = request.user

            mcq_responses = QuestionMCQResponse.objects.filter(
                question__quiz=quiz,
                host=host
            )

            written_responses = QuestionWrittenResponse.objects.filter(
                question__quiz=quiz,
                host=host
            )

            dragdrop_responses = QuestionDragDropResponse.objects.filter(
                question__quiz=quiz,
                host=host
            )

            all_responses = list(mcq_responses) + list(written_responses) + list(dragdrop_responses)

            csv_response = HttpResponse(
                content_type='text/csv',
                headers={'Content-Disposition': f'attachment; filename="{quiz.title}_result.csv"'}
            )

            writer = csv.writer(csv_response)
            writer.writerow(["Question Text", "Username", "User Answer", "Correct"])

            for response_obj in all_responses: 
                question = response_obj.question
                user = response_obj.user
                answer = response_obj.response
                is_correct = "Yes" if response_obj.is_correct else "No"

                if isinstance(question, MultipleChoiceQuestion):
                    options = [question.option_1, question.option_2, question.option_3, question.option_4]
                    
                    try:
                        answer_index = int(answer) - 1 
                        if 0 <= answer_index < len(options):
                            response_text = options[answer_index]
                        else:
                            response_text = "Invalid Choice"
                    except ValueError:
                        response_text = "Invalid Choice"

                else:
                    response_text = answer

                writer.writerow([question.text, user, response_text, is_correct])

            return csv_response
        
        except Quiz.DoesNotExist:
            messages.error(request, "Quiz not found!")
            return redirect('home')

        
class UpdateQuizView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to update a quiz."""
    template_name = 'update-quiz.html'

    def dispatch(self, request, *args, **kwargs):
        self.quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        if self.quiz.created_by != request.user:
            messages.error(request, "You are not allowed to update this quiz!")
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, quiz_id):
        quiz_form = QuizForm(instance=self.quiz)
        return render(request, self.template_name, {'quiz_form': quiz_form, 'quiz': self.quiz})

    def post(self, request, quiz_id):
        quiz_form = QuizForm(request.POST, instance=self.quiz)
        if quiz_form.is_valid():
            quiz_form.save()
            messages.success(request, "Quiz updated successfully!")
            return redirect('quizDetails', quiz_id=self.quiz.id)
        
        return render(request, self.template_name, {'quiz_form': quiz_form, 'quiz': self.quiz})


class UpdateQuestionView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to update a question."""
    template_name = 'update-question.html'

    def dispatch(self, request, *args, **kwargs):
        self.quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        
        try:
            self.question = self._get_question_by_id(self.kwargs['question_id']) 
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('quizDetails', quiz_id=self.quiz.id)

        if self.quiz.created_by != request.user:
            messages.error(request, "You are not allowed to update this question!")
            return redirect('quizDetails', quiz_id=self.quiz.id)

        return super().dispatch(request, *args, **kwargs)

    def _get_question_by_id(self, question_id):
        """Helper method to get the concrete question type."""
        question = None
        for question_type in [MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion]:
            question = question_type.objects.filter(id=question_id, quiz=self.quiz).first()
            if question:
                break
        
        if not question:
            raise ValueError(f"Question with id {question_id} not found for the given quiz.")
        
        return question

    def get(self, request, quiz_id, question_id):
        form = self._get_form_for_question_type(self.question, data=None)
        return render(request, self.template_name, {'form': form, 'quiz': self.quiz, 'question': self.question})

    def post(self, request, quiz_id, question_id):
        form = self._get_form_for_question_type(self.question, data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Question updated successfully!")
            return redirect('quizDetails', quiz_id=self.quiz.id)
        return render(request, self.template_name, {'form': form, 'quiz': self.quiz, 'question': self.question})

    def _get_form_for_question_type(self, question, data=None):
        """Helper method to get the appropriate form based on question type"""
        if isinstance(question, MultipleChoiceQuestion):
            return MultipleChoiceQuestionForm(data=data, instance=question, quiz=self.quiz)
        if isinstance(question, DragDropQuestion):
            return DragDropQuestionForm(data=data, instance=question, quiz=self.quiz)
        if isinstance(question, WrittenQuestion):
            return WrittenQuestionForm(data=data, instance=question, quiz=self.quiz)


class DeleteQuizView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to delete a quiz."""
    def dispatch(self, request, *args, **kwargs):
        self.quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        if self.quiz.created_by != request.user:
            messages.error(request, "You are not allowed to delete this quiz!")
            return redirect('quizDetails', quiz_id=self.quiz.id)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, quiz_id):
        return render(request, 'delete-quiz.html', {'quiz': self.quiz})

    def post(self, request, quiz_id):
        self.quiz.delete()
        messages.success(request, "Quiz deleted successfully!")
        return redirect('home')


class DeleteQuestionView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to delete a question."""
    def dispatch(self, request, *args, **kwargs):
        self.quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        
        try:
            self.question = self._get_question_by_id(self.kwargs['question_id'])
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('quizDetails', quiz_id=self.quiz.id)
        
        if self.quiz.created_by != request.user:
            messages.error(request, "You are not allowed to delete this question!")
            return redirect('quizDetails', quiz_id=self.quiz.id)
        return super().dispatch(request, *args, **kwargs)

    def _get_question_by_id(self, question_id):
        """Helper method to get the concrete question type."""
        question = None
        for question_type in [MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion]:
            question = question_type.objects.filter(id=question_id, quiz=self.quiz).first()
            if question:
                break
        
        if not question:
            raise ValueError(f"Question with id {question_id} not found for the given quiz.")
        
        return question

    def get(self, request, quiz_id, question_id):
        return render(request, 'delete-question.html', {'quiz': self.quiz, 'question': self.question})

    def post(self, request, quiz_id, question_id):
        self.question.delete()
        messages.success(request, "Question deleted successfully!")
        return redirect('quizDetails', quiz_id=self.quiz.id)


class CopyQuizView(LoginRequiredMixin, TeacherRequiredMixin, View):
    """View to copy a quiz made by another user."""
    def dispatch(self, request, *args, **kwargs):
        self.quiz = get_object_or_404(Quiz, id=self.kwargs['quiz_id'])
        
        if self.quiz.created_by == request.user:
            messages.error(request, "You cannot copy a quiz made by you!")
            return redirect('quizDetails', quiz_id=self.quiz.id)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, quiz_id):
        quiz = self.quiz
        # Create a copy of the quiz with the new title format and set the creator to the current user
        quiz_copy = Quiz(
            title=f"Copy of: {quiz.title}",
            description=quiz.description,
            subject=quiz.subject,
            created_by=request.user,
            is_private=True
        )
        quiz_copy.save()
        
        # Copy all multiple choice questions
        mcq_questions = MultipleChoiceQuestion.objects.filter(quiz=quiz)
        for question in mcq_questions:
            MultipleChoiceQuestion.objects.create(
                quiz=quiz_copy,
                text=question.text,
                question_type=question.question_type,
                is_latex=question.is_latex,
                option_1=question.option_1,
                option_2=question.option_2,
                option_3=question.option_3,
                option_4=question.option_4,
                is_latex_option_1=question.is_latex_option_1,
                is_latex_option_2=question.is_latex_option_2,
                is_latex_option_3=question.is_latex_option_3,
                is_latex_option_4=question.is_latex_option_4,
                is_correct_option_1=question.is_correct_option_1,
                is_correct_option_2=question.is_correct_option_2,
                is_correct_option_3=question.is_correct_option_3,
                is_correct_option_4=question.is_correct_option_4
            )
        
        # Copy all drag and drop questions
        drag_drop_questions = DragDropQuestion.objects.filter(quiz=quiz)
        for question in drag_drop_questions:
            DragDropQuestion.objects.create(
                quiz=quiz_copy,
                text=question.text,
                question_type=question.question_type,
                is_latex=question.is_latex,
                correct_answer=question.correct_answer,
                draggable_words=question.draggable_words
            )
        
        # Copy all written questions
        written_questions = WrittenQuestion.objects.filter(quiz=quiz)
        for question in written_questions:
            WrittenQuestion.objects.create(
                quiz=quiz_copy,
                text=question.text,
                question_type=question.question_type,
                is_latex=question.is_latex,
                answer=question.answer
            )
        
        messages.success(request, "Quiz copied successfully!")
        return redirect('quizDetails', quiz_id=quiz_copy.id)
