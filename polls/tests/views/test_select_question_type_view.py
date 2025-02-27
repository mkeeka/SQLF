from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import User, Quiz
from polls.forms import QuestionTypeForm


class SelectQuestionTypeViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=2)
        self.student_quiz = Quiz.objects.get(pk=1)
        self.client.force_login(self.teacher)
        self.url = reverse("select_question_type", kwargs={"quiz_id": self.quiz.id})

    def test_get_select_question_type_view_as_owner(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "select-question-type.html")
        self.assertIsInstance(response.context['question_type_form'], QuestionTypeForm)
        self.assertEqual(response.context['quiz'], self.quiz)

    def test_get_select_question_type_view_as_non_owner(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("select_question_type", kwargs={"quiz_id": self.quiz.id}))
        self.assertRedirects(response, reverse("home"))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "You are not allowed to add questions to this quiz!")

    def test_post_select_question_type_view_as_owner_valid_form(self):
        self.client.force_login(self.teacher)
        data = {"question_type": "MCQ"}
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "MCQ"}))

    def test_post_select_question_type_view_as_owner_invalid_form(self):
        self.client.force_login(self.teacher)
        data = {}
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "select-question-type.html")
        self.assertFormError(response.context["question_type_form"], "question_type", "This field is required.")

    def test_post_select_question_type_view_as_non_owner(self):
        self.client.force_login(self.student)
        data = {"question_type": "MCQ"}
        response = self.client.post(reverse("select_question_type", kwargs={"quiz_id": self.quiz.id}), data)
        self.assertRedirects(response, reverse("home"))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "You are not allowed to add questions to this quiz!")
