"""Unit tests for the Quiz and Question models."""
from django.core.exceptions import ValidationError
from django.test import TestCase
from polls.models import User, Quiz, Question

class QuizModelTestCase(TestCase):
    """Unit tests for the Quiz model."""

    fixtures = ['polls/tests/fixtures/default_users.json',
                'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        """Set up test data."""
        self.teacher = User.objects.get(username="janedoe")
        self.quiz = Quiz.objects.get(title="Sample Quiz")

    def test_valid_quiz(self):
        """Test that a valid quiz passes validation."""
        self._assert_quiz_is_valid()

    def test_title_must_not_be_blank(self):
        """Test that a quiz title cannot be empty."""
        self.quiz.title = ''
        self._assert_quiz_is_invalid()

    def test_title_must_be_unique(self):
        """Test that a quiz title must be unique."""
        second_quiz = Quiz(
            title="Sample Quiz",  
            description="Another quiz (same name as first)",
            created_by=self.teacher
        )
        self._assert_model_is_invalid(second_quiz)

    def test_title_may_contain_200_characters(self):
        """Test that a quiz title can be 200 characters long."""
        self.quiz.title = 'x' * 200
        self._assert_quiz_is_valid()

    def test_title_must_not_exceed_200_characters(self):
        """Test that a quiz title cannot exceed 200 characters."""
        self.quiz.title = 'x' * 201
        self._assert_quiz_is_invalid()

    def test_description_can_be_blank(self):
        """Test that the description field can be blank."""
        self.quiz.description = ''
        self._assert_quiz_is_valid()

    def test_created_by_must_be_teacher(self):
        """Test that only a teacher can create a quiz."""
        student = User.objects.get(username="johndoe")
        self.quiz.created_by = student
        self._assert_quiz_is_invalid()

    def test_quiz_str_method(self):
        """Test the __str__ method of the Quiz model."""
        self.assertEqual(str(self.quiz), "Sample Quiz")

    def _assert_quiz_is_valid(self):
        """Helper function to check if the quiz is valid."""
        try:
            self.quiz.full_clean()
        except ValidationError:
            self.fail('Test quiz should be valid')

    def _assert_quiz_is_invalid(self):
        """Helper function to check if the quiz is invalid."""
        with self.assertRaises(ValidationError):
            self.quiz.full_clean()

    def _assert_model_is_invalid(self, model_instance):
        """Helper function to check if a model instance is invalid."""
        with self.assertRaises(ValidationError):
            model_instance.full_clean()


class QuestionModelTestCase(TestCase):
    """Unit tests for the Question model."""

    fixtures = ['polls/tests/fixtures/default_users.json',
                'polls/tests/fixtures/default_quizzes.json']

    def setUp(self):
        """Set up test data."""
        self.teacher = User.objects.get(username="janedoe")

        self.quiz = Quiz.objects.get(title="Math Quiz")

        self.question = Question.objects.get(quiz=self.quiz)

    def test_valid_question(self):
        """Test that a valid question passes validation."""
        self._assert_question_is_valid()

    def test_question_text_must_not_be_blank(self):
        """Test that a question text cannot be empty."""
        self.question.text = ''
        self._assert_question_is_invalid()

    def test_quiz_field_must_not_be_blank(self):
        """Test that a question must be associated with a quiz."""
        self.question.quiz = None
        self._assert_question_is_invalid()

    def test_correct_option_must_be_between_1_and_4(self):
        """Test that correct_option must be within the valid range."""
        self.question.correct_option = 5  
        self._assert_question_is_invalid()

    def test_correct_option_can_be_1_to_4(self):
        """Test that correct_option can be any value from 1 to 4."""
        for i in range(1, 5):
            self.question.correct_option = i
            self._assert_question_is_valid()

    def test_question_str_method(self):
        """Test the __str__ method of the Question model."""
        self.assertEqual(str(self.question), "What is 2 + 2?")

    def _assert_question_is_valid(self):
        """Helper function to check if the question is valid."""
        try:
            self.question.full_clean()
        except ValidationError:
            self.fail('Test question should be valid')

    def _assert_question_is_invalid(self):
        """Helper function to check if the question is invalid."""
        with self.assertRaises(ValidationError):
            self.question.full_clean()
