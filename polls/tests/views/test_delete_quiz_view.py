from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz

class DeleteQuizViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.creator_teacher = User.objects.get(pk=2)
        self.other_teacher = User.objects.get(pk=3)
        self.quiz = Quiz.objects.get(pk=2)
        self.url = reverse("delete_quiz", kwargs={"quiz_id": self.quiz.id})

    def test_get_delete_quiz_when_not_creator(self):
        self.client.force_login(self.other_teacher)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "You are not allowed to delete this quiz!")

    def test_get_delete_quiz_when_creator(self):
        self.client.force_login(self.creator_teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delete-quiz.html')
        self.assertContains(response, self.quiz.title)

    def test_post_delete_quiz_when_creator(self):
        self.client.force_login(self.creator_teacher)
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("home"))
        self.assertContains(response, "Quiz deleted successfully!")
        self.assertFalse(Quiz.objects.filter(id=self.quiz.id).exists())

    def test_post_delete_quiz_when_not_creator(self):
        self.client.force_login(self.other_teacher)
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "You are not allowed to delete this quiz!")
        self.assertTrue(Quiz.objects.filter(id=self.quiz.id).exists())



