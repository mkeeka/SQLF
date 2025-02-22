from django.core.exceptions import ValidationError
from django.test import TestCase
from polls.models import User, Quiz, Question


class QuizModelTestCase(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=1)

    def test_valid_quiz(self):
        self._assert_quiz_is_valid()

    def test_title_must_not_be_blank(self):
        self.quiz.title = ''
        self._assert_quiz_is_invalid()

    def test_title_must_be_unique(self):
        second_quiz = Quiz(title="Sample Quiz", description="Another quiz", created_by=self.teacher)
        self._assert_model_is_invalid(second_quiz)

    def test_title_may_contain_200_characters(self):
        self.quiz.title = 'x' * 200
        self._assert_quiz_is_valid()

    def test_title_must_not_exceed_200_characters(self):
        self.quiz.title = 'x' * 201
        self._assert_quiz_is_invalid()

    def test_description_can_be_blank(self):
        self.quiz.description = ''
        self._assert_quiz_is_valid()

    def test_created_by_must_be_teacher(self):
        self.quiz.created_by = self.student
        self._assert_quiz_is_invalid()

    def test_quiz_str_method(self):
        self.assertEqual(str(self.quiz), "Sample Quiz")

    def _assert_quiz_is_valid(self):
        try:
            self.quiz.full_clean()
        except ValidationError:
            self.fail('Test quiz should be valid')

    def _assert_quiz_is_invalid(self):
        with self.assertRaises(ValidationError):
            self.quiz.full_clean()

    def _assert_model_is_invalid(self, model_instance):
        with self.assertRaises(ValidationError):
            model_instance.full_clean()


class QuestionModelTestCase(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        self.quiz = Quiz.objects.get(pk=2)
        self.question = Question.objects.get(pk=1)

    def test_valid_question(self):
        self._assert_question_is_valid()

    def test_question_text_must_not_be_blank(self):
        self.question.text = ''
        self._assert_question_is_invalid()

    def test_quiz_field_must_not_be_blank(self):
        self.question.quiz = None
        self._assert_question_is_invalid()

    def test_multiple_correct_options_are_allowed(self):
        self.question.is_correct_option_1 = True
        self.question.is_correct_option_2 = True
        self._assert_question_is_valid()

    def test_at_least_one_correct_option_required(self):
        """Test that ValidationError is raised if no correct option is marked."""
        self.question.is_correct_option_1 = False
        self.question.is_correct_option_2 = False
        self.question.is_correct_option_3 = False
        self.question.is_correct_option_4 = False

        with self.assertRaises(ValidationError) as context:
            self.question.full_clean()
        
        self.assertEqual(str(context.exception), "{'__all__': ['At least one option must be marked as correct.']}")

    def test_save_calls_clean_method(self):
        self.question.is_correct_option_1 = False
        self.question.is_correct_option_2 = False
        self.question.is_correct_option_3 = False
        self.question.is_correct_option_4 = False

        with self.assertRaises(ValidationError):
            self.question.save()

    def test_question_saves_successfully_when_valid(self):
        valid_question = Question(
            quiz=self.quiz,
            text="What is 3 + 3?",
            option_1="5",
            option_2="6",
            option_3="7",
            option_4="8",
            is_correct_option_1=False,
            is_correct_option_2=True,
            is_correct_option_3=False,
            is_correct_option_4=False
        )

        try:
            valid_question.full_clean()
            valid_question.save()
        except ValidationError:
            self.fail("Valid question should be saved successfully.")

        self.assertIsNotNone(valid_question.pk)

    def test_question_str_method(self):
        self.assertEqual(str(self.question), self.question.text)

    def _assert_question_is_valid(self):
        try:
            self.question.full_clean()
        except ValidationError:
            self.fail('Test question should be valid')

    def _assert_question_is_invalid(self):
        with self.assertRaises(ValidationError):
            self.question.full_clean()
