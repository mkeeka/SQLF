from unittest.mock import MagicMock
import uuid
from django.test import TestCase
from django.urls import reverse
from polls.forms.QuizCreationForms import DragDropQuestionForm, WrittenQuestionForm
from polls.models import User, Quiz, MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion
from polls.models.QuestionResponse import QuestionDragDropResponse

class UpdateQuestionViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=2)
        self.mcq_question = MultipleChoiceQuestion.objects.get(pk=1)
        self.dragdrop_question = DragDropQuestion.objects.get(pk=2)
        self.written_question = WrittenQuestion.objects.get(pk=3)

    
    def test_dragdrop_update_correctness_exact_match(self):
        """Test update_correctness for DragDrop with exact match"""
        # Configure the question
        self.dragdrop_question.correct_answer = "apple orange banana"
        self.dragdrop_question.save()

        # Test with exact match
        response = QuestionDragDropResponse.objects.create(
            user=self.student.username,
            response=str(["apple", "orange", "banana"]),
            host=self.teacher,
            question=self.dragdrop_question,
            quiz=self.quiz
        )
        response.update_correctness()
        self.assertTrue(response.is_correct)

    def test_get_update_question_with_invalid_question_id(self):
        invalid_question_id = uuid.uuid4()
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": invalid_question_id})

        self.client.force_login(self.teacher)
        response = self.client.get(url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, f"Question with id {invalid_question_id} not found for the given quiz.")

    def test_get_update_question_when_question_not_found(self):
        non_existent_question = uuid.uuid4()
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": non_existent_question})

        self.client.force_login(self.teacher)
        response = self.client.get(url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, f"Question with id {non_existent_question} not found for the given quiz.")

    def test_get_update_question_with_valid_data(self):
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.mcq_question.id})

        self.client.force_login(self.teacher)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_post_update_question_with_valid_data(self):
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.mcq_question.id})
        data = {
            "text": "What is 10 + 10?",
            "option_1": "15",
            "option_2": "20",
            "option_3": "25",
            "option_4": "30",
            "is_correct_option_1": False,
            "is_correct_option_2": True,
            "is_correct_option_3": False,
            "is_correct_option_4": False
        }

        self.client.force_login(self.teacher)
        response = self.client.post(url, data, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.mcq_question.refresh_from_db()
        self.assertEqual(self.mcq_question.text, "What is 10 + 10?")
        self.assertEqual(self.mcq_question.option_2, "20")

    def test_post_update_question_with_invalid_data(self):
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.mcq_question.id})
        data = {"text": "", "option_1": "8", "option_2": "9", "option_3": "10", "option_4": "11"}

        self.client.force_login(self.teacher)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")

    def test_post_update_question_invalid_user(self):
        invalid_user = User.objects.create(
            username="invalid_user", password="password", email="non_teacher@example.com", role="teacher"
        )
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.mcq_question.id})
        data = {
            "text": "Updated question text",
            "option_1": "2",
            "option_2": "3",
            "option_3": "4",
            "option_4": "5",
            "is_correct_option_1": False,
            "is_correct_option_2": False,
            "is_correct_option_3": True,
            "is_correct_option_4": False,
        }

        self.client.force_login(invalid_user)
        response = self.client.post(url, data, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "You are not allowed to update this question!")

    def test_get_update_dragdrop_question(self):
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.dragdrop_question.id})
        self.client.force_login(self.teacher)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "update-question.html")
        self.assertIsInstance(response.context["form"], DragDropQuestionForm)

    def test_get_update_written_question(self):
        url = reverse("update_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.written_question.id})
        self.client.force_login(self.teacher)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "update-question.html")
        self.assertIsInstance(response.context["form"], WrittenQuestionForm)
    
