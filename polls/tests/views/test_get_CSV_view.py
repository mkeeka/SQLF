from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz
from polls.models.QuestionResponse import QuestionResponse

class GetCSVViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
        "polls/tests/fixtures/default_questionResponse.json",
    ]
    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=3)
        self.client.force_login(self.teacher)
        self.export_url = reverse("export_quiz_csv", kwargs={"quiz_id": self.quiz.pk})
    
    def test_export_csv_includes_question_responses(self):
        response = self.client.get(self.export_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")

        csv_content = response.content.decode("utf-8")

        self.assertIn("What is 1 + 1?", csv_content)
        self.assertIn("2", csv_content)
        self.assertIn("Yes", csv_content) 

        self.assertIn("What is the sun?", csv_content)
        self.assertIn("Moon", csv_content)
        self.assertIn("No", csv_content)

        self.assertIn("johndoe", csv_content) 

        print("CSV export includes QuestionResponse data as expected!")
    
    def test_empty_csv(self):
        QuestionResponse.objects.filter(host=2).delete()
        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8").splitlines()
        self.assertEqual(len(csv_content), 1)

    def test_csv_headers(self):
        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8").splitlines()
        self.assertEqual(csv_content[0], "Question Text,Username,User Answer,Correct")

    def test_export_csv_as_student(self):
        self.client.force_login(self.student)
        response = self.client.get(self.export_url)
        self.assertEqual(response.status_code, 403)