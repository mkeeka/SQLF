from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from polls.models import Quiz
import polls.views as views
from django.core.cache import cache

class HomeViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]
    
    def setUp(self):
        self.User = get_user_model()
        self.teacher = self.User.objects.get(pk=2)
        self.student = self.User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=2)
        
        cache.clear()
        
        if hasattr(views, 'selectedQuiz'):
            views.selectedQuiz = {}
    
    
    def test_home_view_unauthenticated_user(self):
        response = self.client.get(reverse('home'))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')
        
        expected_messages = [
            {"text": "Log in to start quiz", "link": "/accounts/login/"},
            {"text": "Create a new quiz", "link": "/create-quiz"},
            {"text": "Join a quiz now", "link": "/home/"},
        ]
        
        self.assertEqual(response.context['labels'], expected_messages)
        self.assertEqual(list(response.context['quizzes']), [])
    
    def test_home_view_recent_quizzes_cache(self):
        self.client.force_login(self.teacher)
        
        cache_key = f"recent_quizzes_{self.teacher.id}"
        cache.set(cache_key, [self.quiz])
        
        response = self.client.get(reverse('home'))
        
        self.assertEqual(list(response.context['rec']), [self.quiz])
    
    def test_home_view_deleted_quiz_in_cache(self):
        self.client.force_login(self.teacher)
        
        deleted_quiz = Quiz(id=9999, title="Deleted Quiz")
        
        cache_key = f"recent_quizzes_{self.teacher.id}"
        cache.set(cache_key, [deleted_quiz, self.quiz])
        
        response = self.client.get(reverse('home'))
        
        self.assertEqual(list(response.context['rec']), [self.quiz])