from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import Quiz, MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion, User

class CopyQuizViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]
    
    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.other_teacher = User.objects.get(pk=3)
        self.quiz = Quiz.objects.get(pk=2)
    
    def test_copy_quiz_as_different_teacher(self):
        self.client.force_login(self.other_teacher)
        response = self.client.get(reverse("copy_quiz", kwargs={"quiz_id": self.quiz.id}))
        self.assertEqual(response.status_code, 302)
        
        copied_quiz = Quiz.objects.filter(title__startswith="Copy of:").first()
        self.assertIsNotNone(copied_quiz)
        self.assertEqual(copied_quiz.created_by, self.other_teacher)
        
        self.assertEqual(MultipleChoiceQuestion.objects.filter(quiz=copied_quiz).count(), MultipleChoiceQuestion.objects.filter(quiz=self.quiz).count())
        self.assertEqual(DragDropQuestion.objects.filter(quiz=copied_quiz).count(), DragDropQuestion.objects.filter(quiz=self.quiz).count())
        self.assertEqual(WrittenQuestion.objects.filter(quiz=copied_quiz).count(), WrittenQuestion.objects.filter(quiz=self.quiz).count())
    
    def test_copy_quiz_as_creator_fails(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("copy_quiz", kwargs={"quiz_id": self.quiz.id}))
        self.assertEqual(response.status_code, 302)
        
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertIn("You cannot copy a quiz made by you!", messages)
    
    def test_copy_quiz_not_logged_in(self):
        response = self.client.get(reverse("copy_quiz", kwargs={"quiz_id": self.quiz.id}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))