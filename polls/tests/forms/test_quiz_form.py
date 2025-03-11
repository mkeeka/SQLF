from django.test import TestCase
from polls.models import User, Quiz, DragDropQuestion
from polls.forms import QuizForm, QuestionTypeForm, MultipleChoiceQuestionForm, DragDropQuestionForm


class QuizFormTest(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=1)
        self.client.force_login(self.teacher)

    def test_create_quiz_form_with_teacher(self):
        form_data = {'title': 'New Quiz', 'subject': 'OTHER', 'description': 'A test quiz'}
        form = QuizForm(data=form_data, user=self.teacher)
        self.assertTrue(form.is_valid())
        quiz = form.save()
        self.assertEqual(quiz.created_by, self.teacher)


class QuestionTypeFormTest(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.client.force_login(User.objects.get(pk=2))

    def test_valid_question_type_form(self):
        form_data = {'question_type': 'MCQ'}
        form = QuestionTypeForm(data=form_data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['question_type'], 'MCQ')

    def test_invalid_question_type_form(self):
        form = QuestionTypeForm(data={})
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 1)


class MultipleChoiceQuestionFormTest(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.client.force_login(User.objects.get(pk=2))
        self.quiz = Quiz.objects.get(pk=1)

    def test_valid_multiple_choice_form(self):
        form_data = {
            'text': 'What is 2 + 2?',
            'option_1': '3',
            'option_2': '4',
            'option_3': '5',
            'option_4': '6',
            'is_correct_option_1': False,
            'is_correct_option_2': True,
            'is_correct_option_3': False,
            'is_correct_option_4': False,
        }
        form = MultipleChoiceQuestionForm(data=form_data, quiz=self.quiz)
        self.assertTrue(form.is_valid())
        question = form.save()
        self.assertEqual(question.text, 'What is 2 + 2?')

    def test_invalid_multiple_choice_form(self):
        form_data = {
            'text': 'What is 2 + 2?',
            'option_1': '',
            'option_2': '4',
            'option_3': '5',
            'option_4': '6',
            'is_correct_option_1': False,
            'is_correct_option_2': True,
            'is_correct_option_3': False,
            'is_correct_option_4': False,
        }
        form = MultipleChoiceQuestionForm(data=form_data, quiz=self.quiz)
        self.assertFalse(form.is_valid())
        self.assertIn('This field is required.', form.errors['option_1'])


class DragDropQuestionFormTest(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.client.force_login(User.objects.get(pk=2))
        self.quiz = Quiz.objects.get(pk=2)
        self.dragdrop_question = DragDropQuestion.objects.create(
            quiz=self.quiz,
            text="Match the terms to their definitions.",
            correct_answer="Definition 1 matches Term A, Definition 2 matches Term B",
            draggable_words=["Term A", "Term B"]
        )

    def test_valid_dragdrop_question_form_initialization(self):
        form = DragDropQuestionForm(instance=self.dragdrop_question, quiz=self.quiz)
        form.is_bound = False
        form.is_valid()
        self.assertEqual(form.fields['draggable_words_field'].initial, "Term A\nTerm B")
        self.assertEqual(form.fields['correct_answer_field'].initial, "Definition 1 matches Term A, Definition 2 matches Term B")

    def test_invalid_dragdrop_question_form_missing_correct_answer(self):
        form_data = {
            'text': 'Match the terms to their definitions.',
            'draggable_words_field': 'Term A\nTerm B',
            'correct_answer_field': '',
        }
        form = DragDropQuestionForm(data=form_data, quiz=self.quiz)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['correct_answer_field'], ['This field is required.'])
