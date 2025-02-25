from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import User, Quiz, Question


class AddQuestionsViewTestCase(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=1)
        self.url = reverse('add_questions', kwargs={'quiz_id': self.quiz.id})

    def test_get_add_questions_view_as_teacher(self):
        self.client.force_login(self.teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'add-questions.html')

    def test_get_add_questions_view_as_student(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse('home'))
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertIn("You are not allowed to add questions to this quiz!", messages)

    def test_post_valid_question_as_teacher(self):
        self.client.force_login(self.teacher)
        form_data = {
            'text': "What is 5 + 3?",
            'option_1': "7",
            'option_2': "8",
            'option_3': "9",
            'option_4': "10",
            'is_correct_option_1': False,
            'is_correct_option_2': True,
            'is_correct_option_3': False,
            'is_correct_option_4': False,
        }
        response = self.client.post(self.url, form_data, follow=True)
        self.assertRedirects(response, self.url)
        self.assertTrue(Question.objects.filter(text="What is 5 + 3?", quiz=self.quiz).exists())
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertIn("Question added successfully!", messages)

    def test_post_invalid_question_as_teacher(self):
        self.client.force_login(self.teacher)
        form_data = {
            'text': "What is 10 + 5?",
            'option_1': "12",
            'option_2': "13",
            'option_3': "14",
            'option_4': "15",
            'is_correct_option_1': False,
            'is_correct_option_2': False,
            'is_correct_option_3': False,
            'is_correct_option_4': False,
        }
        response = self.client.post(self.url, form_data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'add-questions.html')
        self.assertFalse(Question.objects.filter(text="What is 10 + 5?", quiz=self.quiz).exists())
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertIn("This question is invalid, please ensure that you have marked at least one option as correct.", messages)

    def test_post_question_as_student(self):
        self.client.force_login(self.student)
        form_data = {
            'text': "What is 2 + 2?",
            'option_1': "3",
            'option_2': "4",
            'option_3': "5",
            'option_4': "6",
            'is_correct_option_1': False,
            'is_correct_option_2': True,
            'is_correct_option_3': False,
            'is_correct_option_4': False,
        }
        response = self.client.post(self.url, form_data, follow=True)
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(Question.objects.filter(text="What is 2 + 2?", quiz=self.quiz).exists())
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertIn("You are not allowed to add questions to this quiz!", messages)