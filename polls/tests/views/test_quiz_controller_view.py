from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from polls.models import Quiz
import polls.views as views

class QuizControllerViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]
    
    def setUp(self):
        self.User = get_user_model()
        self.teacher = self.User.objects.get(pk=2)
        self.quiz = Quiz.objects.get(pk=2)

        if hasattr(views, 'selectedQuiz'):
            views.selectedQuiz = {}
        
        if hasattr(views, 'authorisedHosts'):
            views.authorisedHosts = []
        
        views.selectedQuiz[self.teacher.username] = self.quiz.id
    
    def test_quiz_controller_authenticated_user(self):
        self.client.force_login(self.teacher)
        
        response = self.client.get(reverse('quizController', kwargs={'hostName': self.teacher.username}))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizController.html')
        
        self.assertEqual(response.context['hostName'], self.teacher.username)
        self.assertEqual(response.context['environment'], settings.ENVIRONMENT)
        self.assertEqual(response.context['quiz'], self.quiz)

        self.assertIn(self.teacher.username, views.authorisedHosts)
    
    def test_quiz_controller_unauthenticated_user(self):
        response = self.client.get(reverse('quizController', kwargs={'hostName': self.teacher.username}))
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('login'))
    
    def test_quiz_controller_no_selected_quiz(self):
        self.client.force_login(self.teacher)
        
        if self.teacher.username in views.selectedQuiz:
            del views.selectedQuiz[self.teacher.username]
        
        response = self.client.get(reverse('quizController', kwargs={'hostName': self.teacher.username}))
        self.assertRedirects(response, reverse('home'))

    
    def test_quiz_controller_nonexistent_quiz(self):
        self.client.force_login(self.teacher)
        
        views.selectedQuiz[self.teacher.username] = 9999
        
        with self.assertRaises(Quiz.DoesNotExist):
            response = self.client.get(reverse('quizController', kwargs={'hostName': self.teacher.username}))
    
    def test_quiz_controller_ignores_url_hostname(self):
        self.client.force_login(self.teacher)
        
        different_host = "different_host"
        
        views.selectedQuiz[self.teacher.username] = self.quiz.id
        
        response = self.client.get(reverse('quizController', kwargs={'hostName': different_host}))
        
        self.assertEqual(response.context['hostName'], self.teacher.username)