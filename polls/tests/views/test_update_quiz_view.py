from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import User, Quiz


class UpdateQuizViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=1)
        self.url = reverse("update_quiz", kwargs={"quiz_id": self.quiz.id})
        
    
    def test_teacher_required(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))
    
    def test_unauthorized_teacher_access(self):
        other_teacher = User.objects.create(
            username="otherteacher",
            email="other@example.org",
            password="password123",
            role="teacher"
        )
        self.client.force_login(other_teacher)
        
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "You are not allowed to update this quiz!")
    
    def test_get_update_quiz_view(self):
        self.client.force_login(self.teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "update-quiz.html")
        
        self.assertContains(response, self.quiz.title)
        self.assertIsNotNone(response.context['quiz_form'])
        self.assertEqual(response.context['quiz'], self.quiz)
    
    def test_post_valid_quiz_form_updates_quiz(self):
        self.client.force_login(self.teacher)
        
        quiz_data = {
            "title": "Updated Sample Quiz",
            "subject": "MATHS",
            "description": "Updated description"
        }
        
        quiz_count_before = Quiz.objects.count()
        response = self.client.post(self.url, quiz_data, follow=True)
        
        self.assertEqual(Quiz.objects.count(), quiz_count_before)
        
        self.quiz.refresh_from_db()
    
        self.assertEqual(self.quiz.title, "Updated Sample Quiz")
        self.assertEqual(self.quiz.subject, "MATHS")
        self.assertEqual(self.quiz.description, "Updated description")
        self.assertEqual(self.quiz.created_by, self.teacher)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "Quiz updated successfully!")
        
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
    
    def test_post_invalid_quiz_form(self):
        self.client.force_login(self.teacher)
        invalid_data = {"title": ""}
        
        response = self.client.post(self.url, invalid_data)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "update-quiz.html")
        self.assertContains(response, "This field is required.")
        
        self.quiz.refresh_from_db()
        self.assertEqual(self.quiz.title, "Sample Quiz")
    
    def test_nonexistent_quiz_returns_404(self):
        self.client.force_login(self.teacher)
        nonexistent_url = reverse("update_quiz", kwargs={"quiz_id": 9999})
        
        response = self.client.get(nonexistent_url)
        self.assertEqual(response.status_code, 404)