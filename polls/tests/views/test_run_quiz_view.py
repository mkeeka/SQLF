from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from polls.models import Quiz
import polls.views as views

class RunQuizViewTestCase(TestCase):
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
    
    def test_run_quiz_increments_hits(self):
        initial_hits = self.quiz.hits
        
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('run_quiz', kwargs={'quiz_id': self.quiz.id}))
        
        self.quiz.refresh_from_db()
        self.assertEqual(self.quiz.hits, initial_hits + 1)
    
    def test_run_quiz_stores_in_selected_quiz(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('run_quiz', kwargs={'quiz_id': self.quiz.id}))
        
        self.assertIn(self.teacher.username, views.selectedQuiz)
        self.assertEqual(views.selectedQuiz[self.teacher.username], self.quiz.id)
    
    def test_run_quiz_redirects_to_quiz_controller(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('run_quiz', kwargs={'quiz_id': self.quiz.id}))
        
        self.assertEqual(response.status_code, 302)
        expected_url = reverse('quizController', kwargs={'hostName': self.teacher.username})
        self.assertRedirects(response, expected_url)
    
    def test_run_quiz_nonexistent_quiz(self):
        self.client.force_login(self.teacher)
        non_existent_id = 9999
        
        with self.assertRaises(Quiz.DoesNotExist):
            response = self.client.get(reverse('run_quiz', kwargs={'quiz_id': non_existent_id}))