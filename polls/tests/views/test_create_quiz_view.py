from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz


class CreateQuizViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.client.force_login(self.teacher)
        self.url = reverse("create_quiz")

    def test_get_create_quiz_view(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "create-quiz.html")

    def test_post_valid_quiz_form_creates_quiz(self):
        quiz_data = {"title": "New Quiz", "subject": "OTHER", "description": "A test quiz"}
        response = self.client.post(self.url, quiz_data, follow=True)
        self.assertEqual(Quiz.objects.count(), 4)
        quiz = Quiz.objects.latest("id")
        self.assertEqual(quiz.title, "New Quiz")
        self.assertEqual(quiz.created_by, self.teacher)
        self.assertRedirects(response, reverse("select_question_type", kwargs={"quiz_id": quiz.id}))

    def test_post_invalid_quiz_form_renders_form_again(self):
        response = self.client.post(self.url, {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "create-quiz.html")
        self.assertContains(response, "This field is required.")
        self.assertEqual(Quiz.objects.count(), 3)
