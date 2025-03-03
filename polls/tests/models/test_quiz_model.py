from django.test import TestCase
from django.core.exceptions import ValidationError
from polls.models import User, Quiz, MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion


class QuizModelTest(TestCase):
    fixtures = [
        'polls/tests/fixtures/default_users.json',
        'polls/tests/fixtures/default_quizzes.json'
    ]
    
    def test_quiz_creation(self):
        quiz = Quiz.objects.get(pk=1)
        user = User.objects.get(pk=2)
        
        self.assertEqual(quiz.title, 'Sample Quiz')
        self.assertEqual(quiz.created_by, user)
        self.assertEqual(quiz.hits, 0)
        self.assertIsNotNone(quiz.created_at)

    def test_quiz_str_method(self):
        quiz = Quiz.objects.get(pk=1)
        self.assertEqual(str(quiz), 'Sample Quiz')


class MultipleChoiceQuestionModelTest(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']
    
    def test_multiple_choice_question_creation(self):
        quiz = Quiz.objects.get(pk=2)
        question = MultipleChoiceQuestion.objects.get(pk=1)
        self.assertEqual(question.quiz, quiz)
        self.assertEqual(question.text, "What is 2 + 2?")
        self.assertEqual(question.question_type, "MCQ")
        self.assertTrue(question.is_correct_option_2)
        self.assertFalse(question.is_correct_option_1)

    def test_multiple_choice_question_validation(self):
        quiz = Quiz.objects.get(pk=2)
        
        with self.assertRaises(ValidationError):
            question = MultipleChoiceQuestion(
                quiz=quiz,
                text="What is 3 + 3?",
                question_type="MCQ",
                option_1="4", option_2="5", option_3="6", option_4="7",
                is_correct_option_1=False, is_correct_option_2=False,
                is_correct_option_3=False, is_correct_option_4=False
            )
            question.clean()

    def test_multiple_choice_question_str_method(self):
        quiz = Quiz.objects.get(pk=2)
        question = MultipleChoiceQuestion.objects.get(pk=1)
        self.assertEqual(str(question), "What is 2 + 2?")


class DragDropQuestionModelTest(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']
    
    def test_drag_drop_question_creation(self):
        quiz = Quiz.objects.get(pk=2)
        question = DragDropQuestion.objects.get(pk=2)
        self.assertEqual(question.quiz, quiz)
        self.assertEqual(question.text, "Match the terms to their definitions.")
        self.assertEqual(question.correct_answer, "Definition 1 matches Term A, Definition 2 matches Term B")
        self.assertEqual(question.draggable_words, ["Term A", "Term B"])

    def test_drag_drop_question_validation(self):
        quiz = Quiz.objects.get(pk=2)
        
        with self.assertRaises(ValidationError):
            question = DragDropQuestion(
                quiz=quiz,
                text="Match the terms to their definitions.",
                question_type="DRAG_DROP",
                correct_answer="",
                draggable_words=["Term A", "Term B"]
            )
            question.clean()

    def test_drag_drop_question_str_method(self):
        quiz = Quiz.objects.get(pk=2)
        question = DragDropQuestion.objects.get(pk=2)
        self.assertEqual(str(question), "Match the terms to their definitions.")


class WrittenQuestionModelTest(TestCase):
    fixtures = ['polls/tests/fixtures/default_users.json', 'polls/tests/fixtures/default_quizzes.json']
    
    def test_written_question_creation(self):
        quiz = Quiz.objects.get(pk=1)
        question = WrittenQuestion.objects.get(pk=3)
        self.assertEqual(question.quiz, quiz)
        self.assertEqual(question.text, "Describe the process of photosynthesis.")
        self.assertEqual(question.question_type, "WRITTEN")

    def test_written_question_str_method(self):
        quiz = Quiz.objects.get(pk=1)
        question = WrittenQuestion.objects.get(pk=3)
        self.assertEqual(str(question), "Describe the process of photosynthesis.")
