import uuid
from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz, MultipleChoiceQuestion

class DeleteQuestionViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.creator_teacher = User.objects.get(pk=2)
        self.other_teacher = User.objects.get(pk=3)
        self.quiz = Quiz.objects.get(pk=2)
        self.question_mcq = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="What is 5 + 5?",
            question_type="MCQ",
            option_1="8",
            option_2="9",
            option_3="10",
            option_4="11",
            is_correct_option_3=True
        )
        self.url = reverse("delete_question", kwargs={"quiz_id": self.quiz.id, "question_id": self.question_mcq.id})

    def test_get_delete_question_when_not_creator(self):
        self.client.force_login(self.other_teacher)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "You are not allowed to delete this question!")

    def test_get_delete_question_when_creator(self):
        self.client.force_login(self.creator_teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delete-question.html')
        self.assertContains(response, self.question_mcq.text)

    def test_post_delete_question_when_creator(self):
        self.client.force_login(self.creator_teacher)
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "Question deleted successfully!")
        self.assertFalse(MultipleChoiceQuestion.objects.filter(id=self.question_mcq.id).exists())

    def test_post_delete_question_when_not_creator(self):
        self.client.force_login(self.other_teacher)
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, "You are not allowed to delete this question!")
        self.assertTrue(MultipleChoiceQuestion.objects.filter(id=self.question_mcq.id).exists())

    def test_get_delete_question_when_question_not_found(self):
        non_existent_question = uuid.uuid4()
        url = reverse("delete_question", kwargs={"quiz_id": self.quiz.id, "question_id": non_existent_question})

        self.client.force_login(self.creator_teacher)
        response = self.client.get(url, follow=True)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        self.assertContains(response, f"Question with id {non_existent_question} not found for the given quiz.")
