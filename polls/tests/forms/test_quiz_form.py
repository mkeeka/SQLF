from django.test import TestCase
from polls.models import User, Quiz
from polls.forms.QuizCreationForms import QuizForm, QuestionForm


class QuizFormTestCase(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)

    def test_valid_quiz_form(self):
        form = QuizForm(data={"title": "New Quiz", "description": "A sample quiz."})
        self.assertTrue(form.is_valid())

    def test_quiz_form_requires_title(self):
        form = QuizForm(data={"title": "", "description": "A sample quiz."})
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_quiz_form_allows_blank_description(self):
        form = QuizForm(data={"title": "Valid Quiz", "description": ""})
        self.assertTrue(form.is_valid())

    def test_quiz_form_assigns_teacher_as_creator(self):
        form = QuizForm(data={"title": "Teacher's Quiz", "description": "A test quiz."}, user=self.teacher)
        self.assertTrue(form.is_valid())
        quiz = form.save(commit=False)
        self.assertEqual(quiz.created_by, self.teacher)



class QuestionFormTestCase(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        self.quiz = Quiz.objects.get(pk=2)

    def test_valid_question_form(self):
        form = QuestionForm(
            data={
                "text": "What is 2 + 2?",
                "option_1": "3",
                "option_2": "4",
                "option_3": "5",
                "option_4": "6",
                "is_correct_option_1": False,
                "is_correct_option_2": True,
                "is_correct_option_3": False,
                "is_correct_option_4": False,
            },
            quiz=self.quiz
        )
        self.assertTrue(form.is_valid())

    def test_question_form_requires_text(self):
        form = QuestionForm(
            data={
                "text": "",
                "option_1": "3",
                "option_2": "4",
                "option_3": "5",
                "option_4": "6",
                "is_correct_option_1": False,
                "is_correct_option_2": True,
                "is_correct_option_3": False,
                "is_correct_option_4": False,
            },
            quiz=self.quiz
        )
        self.assertFalse(form.is_valid())
        self.assertIn("text", form.errors)

    def test_question_form_requires_at_least_one_correct_option(self):
        form = QuestionForm(
            data={
                "text": "What is 2 + 2?",
                "option_1": "3",
                "option_2": "4",
                "option_3": "5",
                "option_4": "6",
                "is_correct_option_1": False,
                "is_correct_option_2": False,
                "is_correct_option_3": False,
                "is_correct_option_4": False,
            },
            quiz=self.quiz
        )
        self.assertFalse(form.is_valid())

    def test_question_form_assigns_quiz(self):
        form = QuestionForm(
            data={
                "text": "What is 2 + 2?",
                "option_1": "3",
                "option_2": "4",
                "option_3": "5",
                "option_4": "6",
                "is_correct_option_1": False,
                "is_correct_option_2": True,
                "is_correct_option_3": False,
                "is_correct_option_4": False,
            },
            quiz=self.quiz
        )
        self.assertTrue(form.is_valid())
        question = form.save(commit=False)
        self.assertEqual(question.quiz, self.quiz)
